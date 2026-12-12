from __future__ import annotations

from datetime import timedelta

from medihelp.contratos import SolicitudAccion
from medihelp.ciclo import ejecutar
from medihelp.errores import ErrorOperativo
from medihelp.identidad.servicio import evaluar
from medihelp.ids import nuevo_id
from medihelp.institucion.modelos import Area, Hospital, Persona, Recurso
from medihelp.inteligencia.estimadores import (
    ContextoEstancia,
    estimador_de,
    probabilidad_hospitalizacion,
    sklearn_disponible,
)
from medihelp.inteligencia.modelos import ModeloVersion, Prediccion, Recomendacion
from medihelp.inteligencia.politica import CamaPolitica, Espera, proyectar, proponer
from medihelp.nucleo.modelos import Episodio, GemeloEstado, ProgramacionCirugia
from medihelp.reporte.modelos import Tramo
from medihelp.nucleo.ocupacion import ocupacion_hospital
from medihelp.reporte.servicio import agregar as agregar_tramo
from medihelp.tiempo import horas_entre

HORIZONTE_HORAS = 4


def _produccion(db, hospital_id: str) -> ModeloVersion:
    fila = (
        db.query(ModeloVersion)
        .filter_by(hospital_id=hospital_id, nombre="estancia", estado="produccion")
        .one_or_none()
    )
    if fila is None:
        raise ErrorOperativo("No hay un modelo de estancia en producción.")
    return fila


def _texto_estancia(horas: float, regla: str, probabilidad: float | None, ahora) -> str:
    if regla == "postoperatorio":
        return (
            f"Con lo ocurrido en el día, el tiempo restante de estancia se estima en {horas:.0f} horas. "
            "La predicción anterior permanece para poder compararla."
        )
    egreso = ahora + timedelta(hours=horas)
    nivel = "alta" if (probabilidad or 0) >= 0.8 else "media" if (probabilidad or 0) >= 0.5 else "baja"
    extra = ""
    if probabilidad is not None:
        extra = f"Probabilidad de hospitalización {nivel} ({probabilidad:.0%}). "
    return (
        f"Anotación: {extra}estancia estimada {horas:.0f} horas; "
        f"egreso probable el {egreso.strftime('%d/%m')} a las {egreso.strftime('%H:%M')}. "
        "Confianza media. No cambia ninguna cama."
    )


def _cirugia_cerrada(db, episodio_id: str) -> bool:
    return (
        db.query(ProgramacionCirugia)
        .filter_by(episodio_id=episodio_id, estado="cerrada")
        .first()
        is not None
    )


def recalcular(db, reloj, hospital_id: str) -> dict:
    ahora = reloj.ahora()
    hospital = db.get(Hospital, hospital_id)
    modelo = _produccion(db, hospital_id)
    estimar = estimador_de(modelo.version)
    episodios = (
        db.query(Episodio)
        .filter(Episodio.hospital_id == hospital_id, Episodio.estado != "cerrado")
        .all()
    )
    areas = {area.id: area for area in db.query(Area).filter_by(hospital_id=hospital_id)}
    anotaciones = 0
    for episodio in episodios:
        ctx = ContextoEstancia(
            servicio=episodio.servicio,
            horas_transcurridas=max(0.0, horas_entre(episodio.abierto_en, ahora)),
            cirugia_cerrada=_cirugia_cerrada(db, episodio.id),
            prolonga=episodio.prolonga,
            avalada=episodio.avalada,
        )
        horas, confianza, regla = estimar(ctx)
        previa = (
            db.query(Prediccion)
            .filter_by(episodio_id=episodio.id, tipo="estancia")
            .order_by(Prediccion.calculado_en.desc())
            .first()
        )
        if previa and previa.valor.get("horas") == horas and previa.valor.get("regla") == regla:
            continue
        probabilidad = None
        ya_hay = db.query(Prediccion).filter_by(episodio_id=episodio.id, tipo="hospitalizacion").first()
        if ya_hay is None:
            probabilidad = probabilidad_hospitalizacion(ctx)
            pred_h = Prediccion(
                id=nuevo_id(), hospital_id=hospital_id, episodio_id=episodio.id, area_id=episodio.area_id,
                tipo="hospitalizacion",
                valor={"probabilidad": probabilidad, "avalada": episodio.avalada},
                confianza=probabilidad, modelo_nombre="hospitalizacion", modelo_version="regla-v001",
                calculado_en=ahora,
            )
            db.add(pred_h)
        egreso = ahora + timedelta(hours=horas)
        prediccion = Prediccion(
            id=nuevo_id(), hospital_id=hospital_id, episodio_id=episodio.id, area_id=episodio.area_id,
            tipo="estancia",
            valor={"horas": horas, "regla": regla, "egreso_estimado": egreso.isoformat()},
            confianza=confianza, modelo_nombre=modelo.nombre, modelo_version=modelo.version,
            calculado_en=ahora,
        )
        db.add(prediccion)
        db.flush()
        agregar_tramo(
            db, reloj, hospital_id=hospital_id, episodio_id=episodio.id, clase="anotacion",
            autor="Motor de inteligencia", accion="estancia",
            texto=_texto_estancia(horas, regla, probabilidad, ahora),
            fuente="inteligencia", resultado="aplicado", prediccion_id=prediccion.id,
        )
        anotaciones += 1

    ocupacion = ocupacion_hospital(db, hospital_id)
    altas = []
    camas_politica = []
    filas = (
        db.query(Recurso, GemeloEstado)
        .join(GemeloEstado, GemeloEstado.recurso_id == Recurso.id)
        .filter(Recurso.hospital_id == hospital_id, Recurso.tipo == "cama", Recurso.activa.is_(True))
        .all()
    )
    for recurso, gemelo in filas:
        if recurso.es_contingencia and not recurso.contingencia_abierta:
            continue
        area = areas.get(recurso.area_id)
        vista = CamaPolitica(
            id=recurso.id, codigo=recurso.codigo, area_id=recurso.area_id or "",
            area_nombre=area.nombre if area else "", tipo_cama=recurso.tipo_cama or "", estado=gemelo.estado,
        )
        camas_politica.append(vista)
        if gemelo.episodio_id:
            episodio = db.get(Episodio, gemelo.episodio_id)
            if episodio and episodio.alta_indicada_en and episodio.estado == "hospitalizado":
                altas.append(vista)
    esperando = []
    for episodio in episodios:
        if episodio.estado == "esperando_cama" and episodio.avalada and episodio.cama_id is None:
            area = areas.get(episodio.area_id)
            esperando.append(
                Espera(
                    episodio.id, episodio.alias_paciente, episodio.area_id or "",
                    area.nombre if area else "", episodio.tipo_cama,
                )
            )
    a_tiempo = proyectar(ocupacion.ocupadas, ocupacion.denominador, hospital.tasa_ingresos_por_hora, HORIZONTE_HORAS, len(altas))
    retrasado = proyectar(ocupacion.ocupadas, ocupacion.denominador, hospital.tasa_ingresos_por_hora, HORIZONTE_HORAS, 0)
    db.add(
        Prediccion(
            id=nuevo_id(), hospital_id=hospital_id, episodio_id=None, area_id=None, tipo="ocupacion",
            valor={
                "horizonte_horas": HORIZONTE_HORAS,
                "a_tiempo": a_tiempo,
                "retrasado": retrasado,
                "ocupadas": ocupacion.ocupadas,
                "dotadas": ocupacion.denominador,
            },
            confianza=0.6, modelo_nombre="ocupacion", modelo_version="tasa-v001", calculado_en=ahora,
        )
    )
    propuestas = proponer(
        esperando=esperando, camas=camas_politica, altas=altas,
        pronostico_a_tiempo=a_tiempo, pronostico_retrasado=retrasado,
        aviso=hospital.aviso_saturacion, horizonte=HORIZONTE_HORAS, porcentaje_actual=ocupacion.porcentaje,
    )
    creadas = _guardar_propuestas(db, reloj, hospital_id, propuestas, ahora)
    db.flush()
    return {
        "anotaciones": anotaciones,
        "recomendaciones": creadas,
        "pronostico_a_tiempo": a_tiempo,
        "pronostico_retrasado": retrasado,
        "modelo": modelo.version,
    }


def _guardar_propuestas(db, reloj, hospital_id: str, propuestas, ahora) -> int:
    creadas = 0
    for propuesta in propuestas:
        codigos = tuple(propuesta.parametros.get("codigos") or [propuesta.parametros.get("codigo")])
        previa = (
            db.query(Recomendacion)
            .filter_by(hospital_id=hospital_id, tipo=propuesta.tipo, estado="pendiente", episodio_id=propuesta.episodio_id)
            .all()
        )
        if any(tuple((fila.parametros or {}).get("codigos") or [(fila.parametros or {}).get("codigo")]) == codigos for fila in previa):
            continue
        rechazada = (
            db.query(Recomendacion)
            .filter_by(hospital_id=hospital_id, tipo=propuesta.tipo, estado="rechazada", episodio_id=propuesta.episodio_id)
            .first()
        )
        if rechazada is not None:
            continue
        fila = Recomendacion(
            id=nuevo_id(), hospital_id=hospital_id, episodio_id=propuesta.episodio_id,
            tipo=propuesta.tipo, accion_codigo=propuesta.accion_codigo,
            accion_propuesta=propuesta.accion_propuesta, parametros=propuesta.parametros,
            motivo=propuesta.motivo, recursos=propuesta.recursos, beneficio=propuesta.beneficio,
            riesgos=propuesta.riesgos, confianza=propuesta.confianza, impacto=propuesta.impacto,
            estado="pendiente", calculado_en=ahora,
        )
        db.add(fila)
        db.flush()
        episodios = list(propuesta.parametros.get("episodios") or [])
        if propuesta.episodio_id and propuesta.episodio_id not in episodios:
            episodios.append(propuesta.episodio_id)
        for episodio_id in episodios:
            agregar_tramo(
                db, reloj, hospital_id=hospital_id, episodio_id=episodio_id, clase="anotacion",
                autor="Motor de inteligencia", accion="recomendacion",
                texto=f"Propuesta: {propuesta.accion_propuesta} {propuesta.motivo}",
                fuente="inteligencia", resultado="pendiente", recomendacion_id=fila.id,
            )
        creadas += 1
    return creadas


def decidir(
    db, reloj, publicador, *, hospital_id: str, recomendacion_id: str, persona_id: str,
    aprobar: bool, solicitud_id: str, dispositivo_id: str | None, confirmada: bool, rfid: str | None,
) -> dict:
    fila = db.get(Recomendacion, recomendacion_id)
    if fila is None or fila.hospital_id != hospital_id:
        raise ErrorOperativo("No se encontró la recomendación.")
    if fila.estado != "pendiente":
        raise ErrorOperativo("Esa recomendación ya fue decidida.")
    persona = db.get(Persona, persona_id)
    if persona is None:
        raise ErrorOperativo("No se encontró a la persona.")
    permiso = evaluar(
        db, reloj,
        SolicitudAccion(
            solicitud_id=solicitud_id + ":permiso",
            hospital_id=hospital_id,
            persona_id=persona_id,
            accion="aprobar_recomendacion",
            dispositivo_id=dispositivo_id,
            fuente="torre",
            confirmada=confirmada,
            confirmacion_rfid=rfid,
            episodio_id=fila.episodio_id,
        ),
    )
    if not permiso.permitido:
        raise ErrorOperativo(permiso.motivo or "Sin permiso para decidir.", "permiso")
    ahora = reloj.ahora()
    if not aprobar:
        fila.estado = "rechazada"
        fila.decidida_por_id = persona.id
        fila.decidida_por_nombre = persona.nombre
        fila.decidida_en = ahora
        _tramo_decision(db, reloj, fila, persona.nombre, False)
        return {"estado": "rechazada", "resultado": "aplicado"}

    datos = dict(fila.parametros or {})
    recurso_id = datos.get("recurso_id")
    solicitud = SolicitudAccion(
        solicitud_id=f"{solicitud_id}:accion",
        hospital_id=hospital_id,
        persona_id=persona_id,
        accion=fila.accion_codigo,
        dispositivo_id=dispositivo_id,
        fuente="torre",
        recurso_id=recurso_id,
        episodio_id=datos.get("episodio_id") or fila.episodio_id,
        confirmada=True,
        confirmacion_rfid=rfid,
        datos=datos,
    )
    ya_escritos = {tramo.id for tramo in db.query(Tramo).filter_by(recomendacion_id=fila.id)}
    _tramo_decision(db, reloj, fila, persona.nombre, True)
    resultado = ejecutar(db, reloj, publicador, solicitud)
    if resultado.resultado not in {"aplicado", "repetido"}:
        for tramo in db.query(Tramo).filter_by(recomendacion_id=fila.id, clase="decision"):
            if tramo.id not in ya_escritos:
                db.delete(tramo)
        fila.estado = "pendiente"
        return {"estado": "pendiente", "resultado": resultado.resultado, "motivo": resultado.motivo}
    fila.estado = "aprobada"
    fila.decidida_por_id = persona.id
    fila.decidida_por_nombre = persona.nombre
    fila.decidida_en = ahora
    return {"estado": "aprobada", "resultado": resultado.resultado, "episodio_id": resultado.episodio_id}


def _tramo_decision(db, reloj, fila: Recomendacion, autor: str, aprobar: bool) -> None:
    verbo = "aprueba" if aprobar else "rechaza"
    texto = f"{autor} {verbo}: {fila.accion_propuesta}"
    episodios = list((fila.parametros or {}).get("episodios") or [])
    if fila.episodio_id and fila.episodio_id not in episodios:
        episodios.append(fila.episodio_id)
    for episodio_id in episodios:
        agregar_tramo(
            db, reloj, hospital_id=fila.hospital_id, episodio_id=episodio_id, clase="decision",
            autor=autor, accion="aprobar_recomendacion" if aprobar else "rechazar_recomendacion",
            texto=texto, fuente="torre", resultado="aplicado", recomendacion_id=fila.id,
        )


def simular_escenario(db, hospital_id: str, cambios: dict) -> dict:
    antes = {gemelo.recurso_id: (gemelo.estado, gemelo.version) for gemelo in db.query(GemeloEstado).filter_by(hospital_id=hospital_id)}
    ocupacion = ocupacion_hospital(db, hospital_id)
    factor = float(cambios.get("demanda_factor", 1))
    quirofanos = int(cambios.get("quirofanos_mantenimiento", 0))
    alargue = int(cambios.get("alargue_minutos", 0))
    ausencias = int(cambios.get("enfermeria_ausente", 0))
    retraso = bool(cambios.get("retraso_altas", False))
    ocupadas = min(ocupacion.denominador, int(round(ocupacion.ocupadas * factor)))
    if retraso:
        ocupadas = min(ocupacion.denominador, ocupadas + max(quirofanos, 0))
    simulado = ocupadas / ocupacion.denominador if ocupacion.denominador else 0
    recuperables = max(0, ocupacion.limpieza - quirofanos)
    optimizadas = max(0, ocupadas - min(recuperables, 6))
    optimizado = optimizadas / ocupacion.denominador if ocupacion.denominador else 0
    despues = {gemelo.recurso_id: (gemelo.estado, gemelo.version) for gemelo in db.query(GemeloEstado).filter_by(hospital_id=hospital_id)}
    return {
        "actual": {"ocupadas": ocupacion.ocupadas, "porcentaje": ocupacion.porcentaje},
        "simulado": {
            "ocupadas": ocupadas,
            "porcentaje": simulado,
            "quirofanos_mantenimiento": quirofanos,
            "alargue_minutos": alargue,
            "enfermeria_ausente": ausencias,
        },
        "optimizado": {"ocupadas": optimizadas, "porcentaje": optimizado},
        "gemelos_intactos": antes == despues,
    }


def aprobar_modelo(db, reloj, hospital_id: str, modelo_id: str, persona_id: str) -> ModeloVersion:
    persona = db.get(Persona, persona_id)
    permiso = evaluar(
        db, reloj,
        SolicitudAccion(
            solicitud_id=nuevo_id(), hospital_id=hospital_id, persona_id=persona_id,
            accion="aprobar_modelo", confirmada=True, fuente="torre",
        ),
    )
    if not permiso.permitido:
        raise ErrorOperativo(permiso.motivo or "Sin permiso para aprobar el modelo.", "permiso")
    fila = db.get(ModeloVersion, modelo_id)
    if fila is None or fila.hospital_id != hospital_id:
        raise ErrorOperativo("No se encontró el modelo.")
    vigentes = (
        db.query(ModeloVersion)
        .filter_by(hospital_id=hospital_id, nombre=fila.nombre, estado="produccion")
        .all()
    )
    for vigente in vigentes:
        vigente.estado = "retirada"
    fila.estado = "produccion"
    fila.aprobada_por = persona.nombre if persona else persona_id
    fila.aprobada_en = reloj.ahora()
    db.flush()
    return fila


def asegurar_sklearn(db, hospital_id: str) -> None:
    if not sklearn_disponible():
        return
    existe = (
        db.query(ModeloVersion)
        .filter_by(hospital_id=hospital_id, version="estancia-sklearn-v001")
        .one_or_none()
    )
    if existe:
        return
    db.add(
        ModeloVersion(
            id="modelo-estancia-sklearn",
            hospital_id=hospital_id,
            nombre="estancia",
            version="estancia-sklearn-v001",
            estado="espera",
            notas="Entrenado con datos sintéticos. Permanece en espera hasta una aprobación explícita.",
        )
    )
    db.flush()


def seguimiento(db, hospital_id: str) -> dict:
    filas = (
        db.query(Prediccion)
        .filter(Prediccion.hospital_id == hospital_id, Prediccion.tipo == "estancia", Prediccion.realidad.is_not(None))
        .all()
    )
    errores = []
    for fila in filas:
        real = (fila.realidad or {}).get("horas_reales")
        estimada = (fila.valor or {}).get("horas")
        if real is None or estimada is None:
            continue
        errores.append(abs(float(real) - float(estimada)))
    mae = sum(errores) / len(errores) if errores else None
    return {"comparaciones": len(errores), "mae_horas": round(mae, 1) if mae is not None else None}


def ultima_ocupacion(db, hospital_id: str) -> dict | None:
    fila = (
        db.query(Prediccion)
        .filter_by(hospital_id=hospital_id, tipo="ocupacion")
        .order_by(Prediccion.calculado_en.desc())
        .first()
    )
    if fila is None:
        return None
    return {"calculado_en": fila.calculado_en, **fila.valor, "modelo_version": fila.modelo_version}
