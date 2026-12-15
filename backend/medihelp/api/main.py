from __future__ import annotations

import json
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response, StreamingResponse

from medihelp.conexion.servicio import incorporar
from medihelp.contratos import SenalEstacion, SolicitudAccion
from medihelp.credenciales import leer_pase
from medihelp.ciclo import ejecutar
from medihelp.db import crear_motor, crear_tablas, fabrica_de, url_por_defecto, vaciar_tablas
from medihelp.errores import ErrorOperativo
from medihelp.estacion.servicio import identificar, resolver_gesto
from medihelp.identidad.servicio import evaluar
from medihelp.ids import nuevo_id
from medihelp.institucion.semilla import HOSPITAL_ID, ROSTER
from medihelp.institucion.servicio import (
    actualizar_meta,
    actualizar_persona,
    asignar_responsabilidad,
    cambiar_conector,
    asegurar_administradores,
    configurar_accion,
    configurar_parametro,
    crear_persona,
    desactivar_persona,
    delegar,
    panorama,
    retirar_asignacion,
    revocar,
)
from medihelp.inteligencia.modelos import ModeloVersion, Prediccion, Recomendacion
from medihelp.inteligencia.servicio import (
    aprobar_modelo,
    asegurar_sklearn,
    decidir,
    recalcular,
    seguimiento,
    simular_escenario,
)
from medihelp.nucleo.modelos import Episodio
from medihelp.publicacion import crear_publicador
from medihelp.historia.servicio import asegurar_historia, ficha_paciente, historia_pdf, listar_pacientes
from medihelp.recorrido.servicio import asegurar_recorrido, recorrido
from medihelp.reloj import RelojSistema, RelojVirtual
from medihelp.reporte.servicio import leer, serializar
from medihelp.simulacion.jornada import correr_jornada, correr_paciente_nuevo, correr_recorridos
from medihelp.tiempo import instante
from medihelp.torre.servicio import cupo, detalle, dispositivos, listar_gemelos, plano, resumen


def _reloj_inicial():
    if os.environ.get("MEDIHELP_RELOJ") == "sistema":
        return RelojSistema()
    return RelojVirtual(instante(6, 40))


def crear_aplicacion(database_url: str | None = None) -> FastAPI:
    destino = database_url or url_por_defecto()

    @asynccontextmanager
    async def vida(app: FastAPI):
        motor = crear_motor(destino)
        crear_tablas(motor)
        app.state.fabrica = fabrica_de(motor)
        app.state.reloj = _reloj_inicial()
        app.state.publicador = crear_publicador(os.environ.get("REDIS_URL"))
        db = app.state.fabrica()
        try:
            from medihelp.institucion.modelos import Hospital

            if db.get(Hospital, HOSPITAL_ID) is None:
                from medihelp.institucion.semilla import sembrar

                sembrar(db)
            asegurar_sklearn(db, HOSPITAL_ID)
            asegurar_administradores(db, app.state.reloj)
            asegurar_recorrido(db, HOSPITAL_ID, app.state.reloj.ahora())
            asegurar_historia(db, HOSPITAL_ID, app.state.reloj.ahora())
            db.commit()
        finally:
            db.close()
        yield

    app = FastAPI(title="Medihelp Capacity Intelligence", lifespan=vida)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(ErrorOperativo)
    async def _error(_request, exc: ErrorOperativo):
        codigo = 401 if exc.codigo == "sesion" else 409
        return JSONResponse({"error": exc.codigo, "mensaje": exc.mensaje}, status_code=codigo)

    def abrir_db(request: Request):
        return request.app.state.fabrica()

    def actor(request: Request, db, pase: str | None):
        if not pase:
            raise ErrorOperativo("Hay que identificarse.", "sesion")
        persona_id, _dispositivo = leer_pase(pase, request.app.state.reloj.ahora())
        from medihelp.institucion.modelos import Persona

        persona = db.get(Persona, persona_id)
        if persona is None or not persona.activa:
            raise ErrorOperativo("La sesión no está vigente.", "sesion")
        return persona

    @app.get("/api/salud")
    def salud():
        return {"estado": "ok", "servicio": "medihelp"}

    @app.get("/api/contexto")
    def contexto(request: Request, hospital_id: str = HOSPITAL_ID):
        db = abrir_db(request)
        try:
            vista = resumen(db, request.app.state.reloj, hospital_id)
            return {
                "hospital_id": vista.hospital_id,
                "hospital": vista.hospital,
                "es_simulacion": vista.es_simulacion,
                "ahora": vista.ahora,
                "turno": vista.turno_legible,
                "ocupacion": vista.ocupacion,
                "meta": vista.meta,
            }
        finally:
            db.close()

    @app.get("/api/torre/resumen")
    def torre_resumen(request: Request, hospital_id: str = HOSPITAL_ID):
        db = abrir_db(request)
        try:
            return resumen(db, request.app.state.reloj, hospital_id)
        finally:
            db.close()

    @app.get("/api/torre/plano")
    def torre_plano(
        request: Request, hospital_id: str = HOSPITAL_ID,
        piso: int | None = None, area: str | None = None, estado: str | None = None, tipo_cama: str | None = None,
    ):
        db = abrir_db(request)
        try:
            return plano(db, hospital_id, piso, area, estado, tipo_cama)
        finally:
            db.close()

    @app.get("/api/torre/gemelos")
    def torre_gemelos(
        request: Request,
        hospital_id: str = HOSPITAL_ID,
        tipo: str | None = None,
        q: str | None = None,
        persona_id: str | None = None,
    ):
        db = abrir_db(request)
        try:
            return listar_gemelos(db, hospital_id, tipo, q, persona_id)
        finally:
            db.close()

    @app.get("/api/torre/recurso/{recurso_id}")
    def torre_recurso(recurso_id: str, request: Request, hospital_id: str = HOSPITAL_ID, persona_id: str | None = None):
        db = abrir_db(request)
        try:
            return detalle(db, hospital_id, recurso_id, persona_id)
        finally:
            db.close()

    @app.get("/api/torre/cupo")
    def torre_cupo(request: Request, tipo_cama: str = "general", hospital_id: str = HOSPITAL_ID):
        db = abrir_db(request)
        try:
            return cupo(db, request.app.state.reloj, hospital_id, tipo_cama)
        finally:
            db.close()

    @app.get("/api/torre/flujo")
    def torre_flujo(request: Request):
        buzon = request.app.state.publicador.suscribir()

        def eventos():
            try:
                while True:
                    mensaje = buzon.obtener(12)
                    if mensaje is None:
                        yield ": keepalive\n\n"
                    else:
                        yield f"data: {json.dumps(mensaje, default=str)}\n\n"
            finally:
                buzon.cerrar()

        return StreamingResponse(eventos(), media_type="text/event-stream")

    @app.get("/api/estaciones")
    def estaciones(request: Request, hospital_id: str = HOSPITAL_ID):
        db = abrir_db(request)
        try:
            return dispositivos(db, hospital_id)
        finally:
            db.close()

    @app.post("/api/estacion/identificar")
    def estacion_identificar(senal: SenalEstacion, request: Request):
        db = abrir_db(request)
        try:
            sesion = identificar(db, request.app.state.reloj, senal)
            db.commit()
            return sesion
        finally:
            db.close()

    @app.post("/api/estacion/gesto")
    def estacion_gesto(cuerpo: dict):
        return {"numero": resolver_gesto(cuerpo.get("numero"), int(cuerpo.get("total") or 0))}

    @app.post("/api/acciones")
    def acciones(solicitud: SolicitudAccion, request: Request, x_pase: str | None = Header(default=None, alias="X-Pase")):
        db = abrir_db(request)
        try:
            persona = actor(request, db, x_pase)
            if persona.id != solicitud.persona_id:
                raise ErrorOperativo("El pase no corresponde a la persona.", "sesion")
            resultado = ejecutar(db, request.app.state.reloj, request.app.state.publicador, solicitud)
            db.commit()
            return resultado
        finally:
            db.close()

    @app.get("/api/decisiones")
    def decisiones(request: Request, hospital_id: str = HOSPITAL_ID):
        db = abrir_db(request)
        try:
            filas = (
                db.query(Recomendacion)
                .filter_by(hospital_id=hospital_id, estado="pendiente")
                .order_by(Recomendacion.calculado_en)
                .all()
            )
            return [_recomendacion(fila) for fila in filas]
        finally:
            db.close()

    @app.post("/api/decisiones/{recomendacion_id}")
    def decidir_recomendacion(
        recomendacion_id: str, cuerpo: dict, request: Request,
        x_pase: str | None = Header(default=None, alias="X-Pase"),
    ):
        db = abrir_db(request)
        try:
            persona = actor(request, db, x_pase)
            resultado = decidir(
                db, request.app.state.reloj, request.app.state.publicador,
                hospital_id=cuerpo.get("hospital_id", HOSPITAL_ID),
                recomendacion_id=recomendacion_id,
                persona_id=persona.id,
                aprobar=bool(cuerpo.get("aprobar")),
                solicitud_id=cuerpo.get("solicitud_id") or nuevo_id(),
                dispositivo_id=cuerpo.get("dispositivo_id") or "torre-muro",
                confirmada=True,
                rfid=cuerpo.get("confirmacion_rfid"),
            )
            db.commit()
            return resultado
        finally:
            db.close()

    @app.get("/api/pacientes")
    def pacientes(request: Request, hospital_id: str = HOSPITAL_ID, q: str | None = None):
        db = abrir_db(request)
        try:
            return listar_pacientes(db, hospital_id, q)
        finally:
            db.close()

    @app.get("/api/pacientes/{paciente_id}")
    def paciente(paciente_id: str, request: Request):
        db = abrir_db(request)
        try:
            return ficha_paciente(db, paciente_id)
        finally:
            db.close()

    @app.get("/api/pacientes/{paciente_id}/historia.pdf")
    def paciente_historia_pdf(paciente_id: str, request: Request):
        db = abrir_db(request)
        try:
            contenido, nombre = historia_pdf(db, request.app.state.reloj, paciente_id)
            return Response(
                content=contenido,
                media_type="application/pdf",
                headers={"Content-Disposition": f'attachment; filename="{nombre}"'},
            )
        finally:
            db.close()

    @app.get("/api/reporte")
    def reportes(request: Request, hospital_id: str = HOSPITAL_ID, abiertos: bool = False):
        db = abrir_db(request)
        try:
            consulta = db.query(Episodio).filter_by(hospital_id=hospital_id)
            if abiertos:
                consulta = consulta.filter(Episodio.estado != "cerrado")
            filas = consulta.order_by(Episodio.abierto_en.desc()).limit(40).all()
            return [
                {
                    "id": fila.id,
                    "paciente": fila.alias_paciente,
                    "servicio": fila.servicio,
                    "estado": fila.estado,
                    "abierto_en": fila.abierto_en,
                    "cerrado_en": fila.cerrado_en,
                    "reingreso": fila.reingreso,
                }
                for fila in filas
            ]
        finally:
            db.close()

    @app.get("/api/reporte/{episodio_id}")
    def reporte(episodio_id: str, request: Request):
        db = abrir_db(request)
        try:
            episodio = db.get(Episodio, episodio_id)
            if episodio is None:
                raise ErrorOperativo("No se encontró el episodio.")
            predicciones = (
                db.query(Prediccion).filter_by(episodio_id=episodio_id, tipo="estancia").order_by(Prediccion.calculado_en).all()
            )
            return {
                "id": episodio.id,
                "paciente": episodio.alias_paciente,
                "servicio": episodio.servicio,
                "estado": episodio.estado,
                "abierto_en": episodio.abierto_en,
                "cerrado_en": episodio.cerrado_en,
                "version_lectura": episodio.estado == "cerrado",
                "tramos": [serializar(tramo) for tramo in leer(db, episodio_id)],
                "recorrido": recorrido(db, episodio_id),
                "estimaciones": [
                    {"horas": pred.valor.get("horas"), "regla": pred.valor.get("regla"), "realidad": pred.realidad}
                    for pred in predicciones
                ],
            }
        finally:
            db.close()

    @app.get("/api/institucion")
    def institucion(request: Request, hospital_id: str = HOSPITAL_ID):
        db = abrir_db(request)
        try:
            return panorama(db, hospital_id)
        finally:
            db.close()

    @app.post("/api/institucion/personas")
    def institucion_crear_persona(cuerpo: dict, request: Request, x_pase: str | None = Header(default=None, alias="X-Pase")):
        db = abrir_db(request)
        try:
            persona = actor(request, db, x_pase)
            creada = crear_persona(db, request.app.state.reloj, cuerpo.get("hospital_id", HOSPITAL_ID), persona.id, cuerpo)
            db.commit()
            return creada
        finally:
            db.close()

    @app.post("/api/institucion/personas/{persona_id}/datos")
    def institucion_datos_persona(persona_id: str, cuerpo: dict, request: Request, x_pase: str | None = Header(default=None, alias="X-Pase")):
        db = abrir_db(request)
        try:
            persona = actor(request, db, x_pase)
            destino = actualizar_persona(db, request.app.state.reloj, cuerpo.get("hospital_id", HOSPITAL_ID), persona.id, persona_id, cuerpo)
            db.commit()
            return {"id": destino.id, "nombre": destino.nombre, "cargo": destino.cargo, "activa": destino.activa}
        finally:
            db.close()

    @app.post("/api/institucion/personas/{persona_id}/responsabilidades")
    def institucion_asignar(persona_id: str, cuerpo: dict, request: Request, x_pase: str | None = Header(default=None, alias="X-Pase")):
        db = abrir_db(request)
        try:
            persona = actor(request, db, x_pase)
            fila, creada = asignar_responsabilidad(
                db, request.app.state.reloj, cuerpo.get("hospital_id", HOSPITAL_ID),
                persona.id, persona_id, cuerpo["accion"], cuerpo.get("area_id") or None, cuerpo.get("turno") or None,
            )
            db.commit()
            return {"id": fila.id, "activa": fila.activa, "creada": creada}
        finally:
            db.close()

    @app.post("/api/institucion/asignaciones/{asignacion_id}/retirar")
    def institucion_retirar(asignacion_id: str, request: Request, x_pase: str | None = Header(default=None, alias="X-Pase")):
        db = abrir_db(request)
        try:
            persona = actor(request, db, x_pase)
            fila = retirar_asignacion(db, request.app.state.reloj, HOSPITAL_ID, persona.id, asignacion_id)
            db.commit()
            return {"id": fila.id, "activa": fila.activa}
        finally:
            db.close()

    @app.post("/api/institucion/personas/{persona_id}")
    def institucion_persona(
        persona_id: str, cuerpo: dict, request: Request,
        x_pase: str | None = Header(default=None, alias="X-Pase"),
    ):
        db = abrir_db(request)
        try:
            persona = actor(request, db, x_pase)
            destino = desactivar_persona(
                db, request.app.state.reloj, cuerpo.get("hospital_id", HOSPITAL_ID),
                persona.id, persona_id, bool(cuerpo.get("activa", False)),
            )
            db.commit()
            return {"id": destino.id, "activa": destino.activa}
        finally:
            db.close()

    @app.post("/api/institucion/meta")
    def institucion_meta(cuerpo: dict, request: Request, x_pase: str | None = Header(default=None, alias="X-Pase")):
        db = abrir_db(request)
        try:
            persona = actor(request, db, x_pase)
            hospital = actualizar_meta(
                db, request.app.state.reloj, cuerpo.get("hospital_id", HOSPITAL_ID), persona.id, cuerpo,
            )
            db.commit()
            return {"meta_ocupacion": hospital.meta_ocupacion, "banda_baja": hospital.banda_baja, "banda_alta": hospital.banda_alta}
        finally:
            db.close()

    @app.post("/api/institucion/acciones/{accion}")
    def institucion_accion(accion: str, cuerpo: dict, request: Request, x_pase: str | None = Header(default=None, alias="X-Pase")):
        db = abrir_db(request)
        try:
            persona = actor(request, db, x_pase)
            fila = configurar_accion(
                db, request.app.state.reloj, cuerpo.get("hospital_id", HOSPITAL_ID), persona.id, accion,
                cuerpo.get("critica"), cuerpo.get("exige_rfid"),
            )
            db.commit()
            return {"accion": fila.accion, "critica": fila.critica, "exige_rfid": fila.exige_rfid}
        finally:
            db.close()

    @app.post("/api/institucion/recorrido/{codigo}")
    def institucion_parametro(codigo: str, cuerpo: dict, request: Request, x_pase: str | None = Header(default=None, alias="X-Pase")):
        db = abrir_db(request)
        try:
            persona = actor(request, db, x_pase)
            fila = configurar_parametro(
                db, request.app.state.reloj, cuerpo.get("hospital_id", HOSPITAL_ID), persona.id, codigo, cuerpo["minutos"],
            )
            db.commit()
            return {"codigo": fila.codigo, "minutos": fila.minutos}
        finally:
            db.close()

    @app.post("/api/institucion/delegaciones")
    def institucion_delegar(cuerpo: dict, request: Request, x_pase: str | None = Header(default=None, alias="X-Pase")):
        db = abrir_db(request)
        try:
            persona = actor(request, db, x_pase)
            fila = delegar(
                db, request.app.state.reloj, cuerpo.get("hospital_id", HOSPITAL_ID),
                persona.id, cuerpo["delegado_id"], cuerpo["accion"], cuerpo.get("horas"), cuerpo.get("motivo") or "",
                cuerpo.get("area_id"),
            )
            db.commit()
            return {"id": fila.id, "estado": fila.estado}
        finally:
            db.close()

    @app.post("/api/institucion/delegaciones/{delegacion_id}/revocar")
    def institucion_revocar(
        delegacion_id: str, request: Request, x_pase: str | None = Header(default=None, alias="X-Pase"),
    ):
        db = abrir_db(request)
        try:
            persona = actor(request, db, x_pase)
            fila = revocar(db, request.app.state.reloj, HOSPITAL_ID, persona.id, delegacion_id)
            db.commit()
            return {"id": fila.id, "estado": fila.estado}
        finally:
            db.close()

    @app.post("/api/institucion/conectores/{tipo}")
    def institucion_conector(
        tipo: str, cuerpo: dict, request: Request, x_pase: str | None = Header(default=None, alias="X-Pase"),
    ):
        db = abrir_db(request)
        try:
            persona = actor(request, db, x_pase)
            conector = cambiar_conector(
                db, request.app.state.reloj, cuerpo.get("hospital_id", HOSPITAL_ID), persona.id, tipo, cuerpo["estado"],
            )
            db.commit()
            return {"tipo": conector.tipo, "estado": conector.estado}
        finally:
            db.close()

    @app.post("/api/inteligencia/recalcular")
    def inteligencia_recalcular(request: Request, hospital_id: str = HOSPITAL_ID):
        db = abrir_db(request)
        try:
            resultado = recalcular(db, request.app.state.reloj, hospital_id)
            db.commit()
            return resultado
        finally:
            db.close()

    @app.post("/api/inteligencia/escenario")
    def inteligencia_escenario(cuerpo: dict, request: Request, hospital_id: str = HOSPITAL_ID):
        db = abrir_db(request)
        try:
            return simular_escenario(db, cuerpo.get("hospital_id", hospital_id), cuerpo)
        finally:
            db.close()

    @app.get("/api/inteligencia/modelos")
    def inteligencia_modelos(request: Request, hospital_id: str = HOSPITAL_ID):
        db = abrir_db(request)
        try:
            filas = db.query(ModeloVersion).filter_by(hospital_id=hospital_id).all()
            return [
                {
                    "id": fila.id, "nombre": fila.nombre, "version": fila.version, "estado": fila.estado,
                    "aprobada_por": fila.aprobada_por, "notas": fila.notas,
                }
                for fila in filas
            ]
        finally:
            db.close()

    @app.post("/api/inteligencia/modelos/{modelo_id}/aprobar")
    def inteligencia_aprobar(
        modelo_id: str, request: Request, x_pase: str | None = Header(default=None, alias="X-Pase"),
        hospital_id: str = HOSPITAL_ID,
    ):
        db = abrir_db(request)
        try:
            persona = actor(request, db, x_pase)
            fila = aprobar_modelo(db, request.app.state.reloj, hospital_id, modelo_id, persona.id)
            db.commit()
            return {"id": fila.id, "estado": fila.estado, "version": fila.version}
        finally:
            db.close()

    @app.get("/api/inteligencia/seguimiento")
    def inteligencia_seguimiento(request: Request, hospital_id: str = HOSPITAL_ID):
        db = abrir_db(request)
        try:
            return seguimiento(db, hospital_id)
        finally:
            db.close()

    @app.get("/api/conexion/conectores")
    def conectores(request: Request, hospital_id: str = HOSPITAL_ID):
        db = abrir_db(request)
        try:
            return panorama(db, hospital_id)["conectores"]
        finally:
            db.close()

    @app.post("/api/conexion/hechos")
    def hechos(cuerpo: dict, request: Request):
        db = abrir_db(request)
        try:
            resultado = incorporar(
                db, request.app.state.reloj, request.app.state.publicador,
                cuerpo.get("hospital_id", HOSPITAL_ID), cuerpo["origen"], cuerpo.get("crudo") or {},
            )
            db.commit()
            return resultado
        finally:
            db.close()

    @app.get("/api/simulacion/roster")
    def roster(request: Request, hospital_id: str = HOSPITAL_ID):
        db = abrir_db(request)
        try:
            from medihelp.institucion.modelos import Hospital

            hospital = db.get(Hospital, hospital_id)
            if hospital is None or not hospital.es_simulacion:
                raise ErrorOperativo("El roster de capacitación solo existe en la institución de demostración.")
            return ROSTER
        finally:
            db.close()

    @app.post("/api/simulacion/jornada")
    def simulacion_jornada(request: Request, x_pase: str | None = Header(default=None, alias="X-Pase")):
        db = abrir_db(request)
        try:
            persona = actor(request, db, x_pase)
            _exigir_simulacion(db, request, persona.id)
            resultado = correr_jornada(db, request.app.state.reloj, request.app.state.publicador)
            db.commit()
            return resultado
        finally:
            db.close()

    @app.post("/api/simulacion/paciente-nuevo")
    def simulacion_paciente_nuevo(request: Request, x_pase: str | None = Header(default=None, alias="X-Pase")):
        db = abrir_db(request)
        try:
            persona = actor(request, db, x_pase)
            _exigir_simulacion(db, request, persona.id)
            resultado = correr_paciente_nuevo(db, request.app.state.reloj, request.app.state.publicador)
            db.commit()
            return resultado
        finally:
            db.close()

    @app.post("/api/simulacion/recorridos")
    def simulacion_recorridos(
        request: Request, cuerpo: dict | None = None, x_pase: str | None = Header(default=None, alias="X-Pase"),
    ):
        db = abrir_db(request)
        try:
            persona = actor(request, db, x_pase)
            _exigir_simulacion(db, request, persona.id)
            cuerpo = cuerpo or {}
            reloj = request.app.state.reloj
            # El recorrido corre en el primer día que el reloj todavía no alcanzó.
            dia = cuerpo.get("dia")
            if dia is None:
                dia = 0 if reloj.ahora() <= instante(6, 40) else (reloj.ahora() - instante(0, 0)).days + 1
            resultado = correr_recorridos(
                db, reloj, request.app.state.publicador,
                pacientes=int(cuerpo.get("pacientes") or 12), semilla=int(cuerpo.get("semilla") or 7), dia=int(dia),
            )
            db.commit()
            return resultado
        finally:
            db.close()

    @app.post("/api/simulacion/reiniciar")
    def simulacion_reiniciar(request: Request, x_pase: str | None = Header(default=None, alias="X-Pase")):
        db = abrir_db(request)
        try:
            persona = actor(request, db, x_pase)
            _exigir_simulacion(db, request, persona.id)
            vaciar_tablas(db)
            db.commit()
            db.expire_all()
            from medihelp.institucion.semilla import sembrar

            sembrar(db)
            asegurar_sklearn(db, HOSPITAL_ID)
            asegurar_recorrido(db, HOSPITAL_ID, request.app.state.reloj.ahora())
            asegurar_historia(db, HOSPITAL_ID, request.app.state.reloj.ahora())
            request.app.state.reloj.fijar(instante(6, 40))
            db.commit()
            return {"estado": "reiniciada", "ahora": request.app.state.reloj.ahora()}
        finally:
            db.close()

    return app


def _exigir_simulacion(db, request, persona_id: str) -> None:
    permiso = evaluar(
        db, request.app.state.reloj,
        SolicitudAccion(
            solicitud_id=nuevo_id(), hospital_id=HOSPITAL_ID, persona_id=persona_id,
            accion="operar_simulacion", confirmada=True, fuente="torre",
        ),
    )
    if not permiso.permitido:
        raise ErrorOperativo(permiso.motivo or "Sin permiso para la simulación.", "permiso")


def _recomendacion(fila: Recomendacion) -> dict:
    return {
        "id": fila.id,
        "tipo": fila.tipo,
        "accion_codigo": fila.accion_codigo,
        "accion_propuesta": fila.accion_propuesta,
        "motivo": fila.motivo,
        "recursos": fila.recursos,
        "beneficio": fila.beneficio,
        "riesgos": fila.riesgos,
        "confianza": fila.confianza,
        "impacto": fila.impacto,
        "estado": fila.estado,
        "calculado_en": fila.calculado_en,
        "episodio_id": fila.episodio_id,
        "parametros": fila.parametros,
    }


def correr() -> None:
    import uvicorn

    puerto = int(os.environ.get("PORT", "8000"))
    uvicorn.run("medihelp.api.main:app", host="0.0.0.0", port=puerto, reload=False)


app = crear_aplicacion()
