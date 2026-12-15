from __future__ import annotations

from medihelp.contratos import ResultadoAccion, SolicitudAccion
from medihelp.errores import ErrorOperativo
from medihelp.identidad.servicio import evaluar
from medihelp.institucion.modelos import EstacionDispositivo, Persona, Recurso
from medihelp.nucleo.acciones import aplicar
from medihelp.nucleo.modelos import Episodio, Evento, GemeloEstado
from medihelp.nucleo.motor import rechazar
from medihelp.recorrido.servicio import anotar_hito, nota_tramo, obstaculo_hito
from medihelp.reporte.servicio import agregar as agregar_tramo


def _recurso(db, solicitud: SolicitudAccion) -> Recurso | None:
    if solicitud.recurso_id:
        recurso = db.get(Recurso, solicitud.recurso_id)
        if recurso and recurso.hospital_id == solicitud.hospital_id:
            return recurso
    codigo = (
        solicitud.datos.get("cama_codigo")
        or solicitud.datos.get("quirofano_codigo")
        or solicitud.datos.get("recurso_codigo")
        or solicitud.datos.get("equipo_codigo")
    )
    if not codigo:
        return None
    return db.query(Recurso).filter_by(hospital_id=solicitud.hospital_id, codigo=codigo).one_or_none()


def _episodio(db, solicitud: SolicitudAccion, recurso: Recurso | None) -> Episodio | None:
    if solicitud.episodio_id:
        episodio = db.get(Episodio, solicitud.episodio_id)
        if episodio and episodio.hospital_id == solicitud.hospital_id:
            return episodio
    if solicitud.datos.get("episodio_id"):
        episodio = db.get(Episodio, solicitud.datos["episodio_id"])
        if episodio and episodio.hospital_id == solicitud.hospital_id:
            return episodio
    if recurso is not None:
        gemelo = db.get(GemeloEstado, recurso.id)
        if gemelo and gemelo.episodio_id:
            return db.get(Episodio, gemelo.episodio_id)
    return None


def _aviso(db, solicitud: SolicitudAccion, recurso: Recurso | None) -> str | None:
    if not solicitud.dispositivo_id or recurso is None or recurso.area_id is None:
        return None
    estacion = db.get(EstacionDispositivo, solicitud.dispositivo_id)
    if estacion is None or estacion.area_id is None or estacion.area_id == recurso.area_id:
        return None
    return "La estación no está en el área de este recurso. Conviene confirmar la ubicación antes de seguir."


def _resultado(evento: Evento, *, repetida: bool, aviso: str | None = None) -> ResultadoAccion:
    if repetida and evento.resultado == "aplicado":
        resultado = "repetido"
    elif evento.resultado == "rechazado":
        resultado = "rechazado"
    else:
        resultado = "aplicado"
    return ResultadoAccion(
        solicitud_id=evento.solicitud_id,
        resultado=resultado,
        evento_id=evento.id,
        motivo=evento.motivo,
        recurso_id=evento.recurso_id,
        estado_anterior=evento.estado_anterior,
        estado_nuevo=evento.estado_nuevo,
        episodio_id=evento.episodio_id,
        aviso_ubicacion=aviso,
        repetida=repetida,
    )


def _codigo(db, recurso_id: str | None) -> str | None:
    if not recurso_id:
        return None
    recurso = db.get(Recurso, recurso_id)
    return recurso.codigo if recurso else None


def ejecutar(db, reloj, publicador, solicitud: SolicitudAccion) -> ResultadoAccion:
    previo = db.query(Evento).filter_by(solicitud_id=solicitud.solicitud_id).one_or_none()
    if previo is not None:
        return _resultado(previo, repetida=True)
    persona = db.get(Persona, solicitud.persona_id)
    if persona is None or persona.hospital_id != solicitud.hospital_id:
        raise ErrorOperativo("La persona no pertenece a esta institución.", "persona")
    recurso = _recurso(db, solicitud)
    episodio = _episodio(db, solicitud, recurso)
    permiso = evaluar(db, reloj, solicitud, recurso, episodio)
    aviso = _aviso(db, solicitud, recurso)
    motivo = None if permiso.permitido else (permiso.motivo or "Permiso rechazado.")
    if motivo is None:
        motivo = obstaculo_hito(db, solicitud, episodio)
    if motivo is not None:
        evento = rechazar(
            db, reloj, solicitud, persona, motivo, recurso,
            episodio.id if episodio else None,
        )
        if episodio is not None:
            agregar_tramo(
                db, reloj,
                hospital_id=solicitud.hospital_id,
                episodio_id=episodio.id,
                clase="hecho",
                autor=persona.nombre,
                accion=solicitud.accion,
                texto=motivo,
                fuente=solicitud.fuente,
                resultado="rechazado",
                recurso_id=recurso.id if recurso else None,
                recurso_codigo=recurso.codigo if recurso else None,
                evento_id=evento.id,
            )
        if publicador is not None:
            publicador.publicar({"tipo": "rechazo", "hospital_id": solicitud.hospital_id, "accion": solicitud.accion})
        return _resultado(evento, repetida=False, aviso=aviso)

    if recurso is not None and solicitud.recurso_id is None:
        solicitud = solicitud.model_copy(update={"recurso_id": recurso.id})
    efecto = aplicar(db, reloj, solicitud, persona, recurso, episodio)
    episodio_id = efecto.episodio_id or (episodio.id if episodio else None)
    if efecto.resultado == "aplicado" and efecto.evento_id and solicitud.confirmacion_rfid:
        evento = db.get(Evento, efecto.evento_id)
        if evento is not None:
            carga = dict(evento.carga or {})
            carga["rfid_confirmada"] = True
            carga["rfid_autor"] = persona.nombre
            carga["rfid_dispositivo"] = solicitud.dispositivo_id
            evento.carga = carga
            if efecto.texto and "RFID" not in efecto.texto:
                efecto.texto += " Confirmada con credencial RFID."
    if efecto.resultado == "aplicado":
        from medihelp.historia.gemelo import sincronizar_por_episodio
        from medihelp.historia.servicio import registrar_procedimiento as guardar_procedimiento
        from medihelp.historia.servicio import registrar_tratamiento as guardar_tratamiento

        if solicitud.accion in {"registrar_tratamiento", "registrar_procedimiento"} and episodio_id:
            episodio_historia = db.get(Episodio, episodio_id)
            if episodio_historia is not None:
                nombre = (solicitud.datos.get("nombre") or "").strip()
                detalle = (solicitud.datos.get("detalle") or "").strip()
                if solicitud.accion == "registrar_tratamiento":
                    guardar_tratamiento(db, reloj, episodio_historia, persona, nombre, detalle, efecto.evento_id)
                else:
                    guardar_procedimiento(db, reloj, episodio_historia, persona, nombre, detalle, efecto.evento_id)
        sincronizar_por_episodio(db, reloj, episodio_id)
    if efecto.resultado == "aplicado" and efecto.evento_id:
        hito = anotar_hito(db, solicitud, db.get(Evento, efecto.evento_id), episodio_id)
        if hito is not None and efecto.texto:
            efecto.texto += nota_tramo(db, hito)
    if episodio_id and efecto.texto:
        agregar_tramo(
            db, reloj,
            hospital_id=solicitud.hospital_id,
            episodio_id=episodio_id,
            clase=efecto.clase,
            autor=persona.nombre,
            accion=solicitud.accion,
            texto=efecto.texto,
            fuente=solicitud.fuente,
            resultado=efecto.resultado,
            recurso_id=efecto.recurso_id,
            recurso_codigo=_codigo(db, efecto.recurso_id),
            estado_anterior=efecto.estado_anterior,
            estado_nuevo=efecto.estado_nuevo,
            evento_id=efecto.evento_id,
        )
    if episodio_id and efecto.nota:
        agregar_tramo(
            db, reloj,
            hospital_id=solicitud.hospital_id,
            episodio_id=episodio_id,
            clase="anotacion",
            autor="Control",
            accion="ventana_operativa",
            texto=efecto.nota,
            fuente="control",
            resultado="aplicado",
            recurso_id=efecto.recurso_id,
            recurso_codigo=_codigo(db, efecto.recurso_id),
        )
    if publicador is not None and efecto.resultado == "aplicado":
        publicador.publicar(
            {
                "tipo": "estado",
                "hospital_id": solicitud.hospital_id,
                "recurso_id": efecto.recurso_id,
                "episodio_id": episodio_id,
                "accion": solicitud.accion,
                "estado": efecto.estado_nuevo,
            }
        )
    return ResultadoAccion(
        solicitud_id=solicitud.solicitud_id,
        resultado=efecto.resultado if efecto.resultado in {"aplicado", "rechazado"} else "rechazado",
        evento_id=efecto.evento_id,
        motivo=efecto.motivo,
        recurso_id=efecto.recurso_id,
        estado_anterior=efecto.estado_anterior,
        estado_nuevo=efecto.estado_nuevo,
        episodio_id=episodio_id,
        aviso_ubicacion=aviso or efecto.aviso,
        repetida=False,
    )
