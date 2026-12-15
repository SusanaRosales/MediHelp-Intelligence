from __future__ import annotations

from datetime import datetime, timedelta

from medihelp.conexion.modelos import ConflictoFuente
from medihelp.ids import nuevo_id
from medihelp.institucion.modelos import Area, Hospital, Persona, Recurso
from medihelp.inteligencia.modelos import Prediccion
from medihelp.nucleo.modelos import Episodio, Evento, GemeloEstado, Paciente, ProgramacionCirugia
from medihelp.nucleo.motor import (
    Efecto,
    cambiar_gemelo,
    efecto_aplicado,
    efecto_rechazo,
    obstaculo,
    rechazar,
    transicion_permitida,
)
from medihelp.nucleo.reglas import SERVICIO_A_AREA
from medihelp.tiempo import horas_entre


def aplicar(db, reloj, solicitud, persona: Persona, recurso: Recurso | None, episodio: Episodio | None) -> Efecto:
    manejador = _MANEJADORES.get(solicitud.accion)
    if manejador is None:
        evento = rechazar(
            db, reloj, solicitud, persona,
            "Esta acción no cambia el estado del hospital.",
            recurso, episodio.id if episodio else solicitud.episodio_id,
        )
        return efecto_rechazo(evento, evento.motivo or "", episodio.id if episodio else None, recurso)
    return manejador(db, reloj, solicitud, persona, recurso, episodio)


def _gemelo(db, recurso: Recurso) -> GemeloEstado:
    return db.get(GemeloEstado, recurso.id)


def _area(db, recurso: Recurso | None) -> Area | None:
    if recurso is None or recurso.area_id is None:
        return None
    return db.get(Area, recurso.area_id)


def _hospital(db, hospital_id: str) -> Hospital:
    return db.get(Hospital, hospital_id)


def _rechazo(db, reloj, solicitud, persona, motivo, recurso, episodio_id) -> Efecto:
    evento = rechazar(db, reloj, solicitud, persona, motivo, recurso, episodio_id)
    return efecto_rechazo(evento, motivo, episodio_id, recurso)


def _primario(
    db, reloj, solicitud, persona, recurso: Recurso, estado_nuevo: str,
    episodio_id: str | None, texto: str, *, clase: str = "hecho", mutar=None, tipo: str | None = None,
    nota: str = "",
) -> Efecto:
    gemelo = _gemelo(db, recurso)
    accion = tipo or solicitud.accion
    motivo = obstaculo(
        db, recurso.hospital_id, recurso.tipo, accion, gemelo.estado, estado_nuevo,
        gemelo.version, solicitud.version_esperada,
    )
    if motivo:
        return _rechazo(db, reloj, solicitud, persona, motivo, recurso, episodio_id)
    evento = cambiar_gemelo(
        db, reloj,
        solicitud_id=solicitud.solicitud_id,
        recurso=recurso,
        estado_nuevo=estado_nuevo,
        autor_tipo="sistema" if persona.es_sistema else "persona",
        autor_id=persona.id,
        autor_nombre=persona.nombre,
        fuente=solicitud.fuente,
        dispositivo_id=solicitud.dispositivo_id,
        tipo=accion,
        episodio_id=episodio_id,
        version_esperada=solicitud.version_esperada,
        mutar=mutar,
    )
    efecto = efecto_aplicado(evento, texto, clase)
    efecto.nota = nota
    return efecto


def _mover_persona(db, reloj, solicitud, persona_autora: Persona, persona_id: str | None, estado_nuevo: str, episodio_id: str | None):
    if not persona_id:
        return None
    recurso = (
        db.query(Recurso)
        .filter_by(hospital_id=solicitud.hospital_id, persona_id=persona_id, tipo="personal")
        .one_or_none()
    )
    if recurso is None:
        return None
    gemelo = _gemelo(db, recurso)
    if not transicion_permitida(db, recurso.hospital_id, "personal", solicitud.accion, gemelo.estado, estado_nuevo):
        return None
    return cambiar_gemelo(
        db, reloj,
        solicitud_id=f"{solicitud.solicitud_id}:persona:{recurso.id}",
        recurso=recurso,
        estado_nuevo=estado_nuevo,
        autor_tipo="sistema" if persona_autora.es_sistema else "persona",
        autor_id=persona_autora.id,
        autor_nombre=persona_autora.nombre,
        fuente=solicitud.fuente,
        dispositivo_id=solicitud.dispositivo_id,
        tipo=solicitud.accion,
        episodio_id=episodio_id,
    )


def _recurso_codigo(db, hospital_id: str, codigo: str | None) -> Recurso | None:
    if not codigo:
        return None
    return db.query(Recurso).filter_by(hospital_id=hospital_id, codigo=codigo).one_or_none()


def _abrir_episodio(
    db, reloj, solicitud, alias: str, identificador: str, servicio: str, motivo: str, avalada: bool,
    episodio_id: str | None, *, reusar: bool = True,
):
    paciente = (
        db.query(Paciente)
        .filter_by(hospital_id=solicitud.hospital_id, identificador=identificador)
        .one_or_none()
    )
    if paciente is None:
        paciente = Paciente(
            id=nuevo_id(), hospital_id=solicitud.hospital_id, alias=alias, identificador=identificador,
        )
        db.add(paciente)
        db.flush()
    else:
        paciente.alias = alias or paciente.alias
    area_codigo, tipo_cama = SERVICIO_A_AREA.get(servicio, ("medicina", "general"))
    if reusar:
        # Si el paciente ya entró por portería, admisiones continúa ese mismo episodio.
        en_porteria = (
            db.query(Episodio)
            .filter_by(hospital_id=solicitud.hospital_id, paciente_id=paciente.id, estado="en_porteria")
            .order_by(Episodio.abierto_en.desc())
            .first()
        )
        if en_porteria is not None:
            area = db.query(Area).filter_by(hospital_id=solicitud.hospital_id, codigo=area_codigo).one()
            en_porteria.alias_paciente = paciente.alias
            en_porteria.servicio = servicio
            en_porteria.motivo_operativo = motivo
            en_porteria.tipo_cama = tipo_cama
            en_porteria.area_id = area.id
            en_porteria.avalada = avalada
            en_porteria.estado = "esperando_cama" if avalada else "en_valoracion"
            db.flush()
            return en_porteria
    previos = db.query(Episodio).filter_by(paciente_id=paciente.id, estado="cerrado").all()
    reingreso = any(previo.motivo_operativo == motivo and motivo for previo in previos)
    area = db.query(Area).filter_by(hospital_id=solicitud.hospital_id, codigo=area_codigo).one()
    elegido = episodio_id or f"EP-{nuevo_id()[:8].upper()}"
    if db.get(Episodio, elegido) is not None:
        elegido = f"EP-{nuevo_id()[:8].upper()}"
    episodio = Episodio(
        id=elegido,
        hospital_id=solicitud.hospital_id,
        paciente_id=paciente.id,
        alias_paciente=paciente.alias,
        servicio=servicio,
        motivo_operativo=motivo,
        tipo_cama=tipo_cama,
        area_id=area.id,
        estado="esperando_cama" if avalada else "en_valoracion",
        avalada=avalada,
        reingreso=reingreso,
        abierto_en=reloj.ahora(),
    )
    db.add(episodio)
    db.flush()
    return episodio


def _es_previo(episodio: Episodio, reloj) -> bool:
    from medihelp.tiempo import asegurar

    return asegurar(episodio.abierto_en) < asegurar(reloj.ahora())


def _evento_sin_gemelo(db, reloj, solicitud, persona, episodio_id, texto, clase, carga=None) -> Efecto:
    evento = Evento(
        id=nuevo_id(),
        solicitud_id=solicitud.solicitud_id,
        hospital_id=solicitud.hospital_id,
        tipo=solicitud.accion,
        ocurrido_en=reloj.ahora(),
        autor_tipo="sistema" if persona.es_sistema else "persona",
        autor_id=persona.id,
        autor_nombre=persona.nombre,
        recurso_id=None,
        episodio_id=episodio_id,
        estado_anterior=None,
        estado_nuevo=None,
        fuente=solicitud.fuente,
        resultado="aplicado",
        dispositivo_id=solicitud.dispositivo_id,
        carga=carga or {},
        version_gemelo=None,
        motivo=None,
    )
    db.add(evento)
    db.flush()
    return efecto_aplicado(evento, texto, clase)


def registrar_paciente(db, reloj, solicitud, persona, recurso, episodio) -> Efecto:
    datos = solicitud.datos
    alias = (datos.get("alias") or "").strip()
    identificador = (datos.get("identificador") or "").strip()
    servicio = datos.get("servicio") or "medicina_interna"
    motivo = datos.get("motivo_operativo") or servicio.replace("_", " ")
    if not alias or not identificador:
        return _rechazo(db, reloj, solicitud, persona, "Faltan el alias y el identificador del paciente.", recurso, None)
    nuevo = _abrir_episodio(
        db, reloj, solicitud, alias, identificador, servicio, motivo, False, datos.get("episodio_id"),
    )
    continua = nuevo.abierto_en is not None and _es_previo(nuevo, reloj)
    texto = (
        (
            f"Paciente {nuevo.alias_paciente} registrada en admisiones. Continúa el episodio {nuevo.id}, abierto en portería."
            if continua
            else f"Paciente {nuevo.alias_paciente} registrada. Se abre el episodio {nuevo.id}."
        )
        + (" Reingreso por el mismo motivo operativo." if nuevo.reingreso else "")
    )
    return _evento_sin_gemelo(db, reloj, solicitud, persona, nuevo.id, texto, "hecho")


def avalar_hospitalizacion(db, reloj, solicitud, persona, recurso, episodio) -> Efecto:
    episodio = episodio or _episodio_de(db, solicitud)
    if episodio is None or episodio.estado != "en_valoracion":
        return _rechazo(db, reloj, solicitud, persona, "No hay un episodio en valoración para avalar.", recurso, None)
    episodio.avalada = True
    episodio.estado = "esperando_cama"
    texto = f"{persona.nombre} avala la hospitalización del episodio {episodio.id}. La cama sigue sin asignarse."
    return _evento_sin_gemelo(db, reloj, solicitud, persona, episodio.id, texto, "decision")


def _episodio_de(db, solicitud) -> Episodio | None:
    if solicitud.episodio_id:
        return db.get(Episodio, solicitud.episodio_id)
    return None


def _cama_compatible(recurso: Recurso, episodio: Episodio) -> str | None:
    if recurso.tipo != "cama":
        return "El recurso no es una cama."
    if recurso.tipo_cama != episodio.tipo_cama:
        return "La cama no es del tipo que el episodio necesita."
    if recurso.area_id != episodio.area_id:
        return "La cama no está en el área del episodio."
    if recurso.es_contingencia and not recurso.contingencia_abierta:
        return "Esa cama de contingencia no está abierta."
    return None


def asignar_cama(db, reloj, solicitud, persona, recurso, episodio) -> Efecto:
    episodio = episodio or _episodio_de(db, solicitud)
    if recurso is None or episodio is None:
        return _rechazo(db, reloj, solicitud, persona, "Hay que indicar la cama y el episodio.", recurso, None)
    if episodio.estado != "esperando_cama" or not episodio.avalada:
        return _rechazo(
            db, reloj, solicitud, persona,
            "La hospitalización todavía no está avalada o la cama ya fue asignada.",
            recurso, episodio.id,
        )
    incompatibilidad = _cama_compatible(recurso, episodio)
    if incompatibilidad:
        return _rechazo(db, reloj, solicitud, persona, incompatibilidad, recurso, episodio.id)

    def mutar(gemelo: GemeloEstado) -> None:
        gemelo.episodio_id = episodio.id
        gemelo.alias_paciente = episodio.alias_paciente
        gemelo.ocupada_desde = None

    efecto = _primario(
        db, reloj, solicitud, persona, recurso, "reservada", episodio.id,
        f"{persona.nombre} reserva la cama {recurso.codigo}. Pasa de disponible a reservada.",
        mutar=mutar,
    )
    if efecto.resultado == "aplicado":
        episodio.cama_id = recurso.id
        episodio.estado = "reservado"
    return efecto


def confirmar_atencion(db, reloj, solicitud, persona, recurso, episodio) -> Efecto:
    if recurso is None:
        return _rechazo(db, reloj, solicitud, persona, "Hay que indicar la cama.", None, None)
    gemelo = _gemelo(db, recurso)
    episodio = db.get(Episodio, gemelo.episodio_id) if gemelo.episodio_id else episodio
    if episodio is None:
        return _rechazo(db, reloj, solicitud, persona, "La cama no tiene un episodio reservado.", recurso, None)
    ahora = reloj.ahora()

    def mutar(estado: GemeloEstado) -> None:
        estado.ocupada_desde = ahora
        estado.responsable_id = persona.id
        estado.alias_paciente = episodio.alias_paciente
        estado.episodio_id = episodio.id

    efecto = _primario(
        db, reloj, solicitud, persona, recurso, "ocupada", episodio.id,
        f"{persona.nombre} confirma la llegada y el inicio de atención. La cama {recurso.codigo} pasa de reservada a ocupada.",
        mutar=mutar,
    )
    if efecto.resultado != "aplicado":
        return efecto
    episodio.estado = "hospitalizado"
    episodio.cama_id = recurso.id
    _mover_persona(db, reloj, solicitud, persona, persona.id, "en_atencion", episodio.id)
    return efecto


def registrar_egreso(db, reloj, solicitud, persona, recurso, episodio) -> Efecto:
    if recurso is None or recurso.tipo != "cama":
        return _rechazo(db, reloj, solicitud, persona, "El egreso se registra sobre la cama ocupada.", recurso, None)
    gemelo = _gemelo(db, recurso)
    episodio = db.get(Episodio, gemelo.episodio_id) if gemelo.episodio_id else episodio
    if episodio is None or episodio.estado != "hospitalizado":
        return _rechazo(db, reloj, solicitud, persona, "No hay un episodio hospitalizado en esa cama.", recurso, None)
    ahora = reloj.ahora()
    responsable = gemelo.responsable_id

    def mutar(estado: GemeloEstado) -> None:
        estado.episodio_id = None
        estado.alias_paciente = None
        estado.ocupada_desde = None
        estado.responsable_id = None

    horas = horas_entre(episodio.abierto_en, ahora)
    predicciones = db.query(Prediccion).filter_by(episodio_id=episodio.id, tipo="estancia").all()
    for pred in predicciones:
        pred.realidad = {"horas_reales": round(horas, 1), "egreso": ahora.isoformat()}
    estimaciones = ""
    if predicciones:
        juntas = ", ".join(f"{pred.valor.get('horas')} h" for pred in predicciones)
        estimaciones = f" Las estimaciones guardadas fueron {juntas}."
    texto = (
        f"{persona.nombre} registra el egreso. La cama {recurso.codigo} pasa a pendiente de limpieza. "
        f"La estancia real del episodio {episodio.id} fue de {horas:.0f} horas.{estimaciones} "
        "El reporte queda como versión de lectura."
    )
    efecto = _primario(db, reloj, solicitud, persona, recurso, "pendiente_limpieza", episodio.id, texto, mutar=mutar)
    if efecto.resultado != "aplicado":
        return efecto
    episodio.estado = "cerrado"
    episodio.cerrado_en = ahora
    _mover_persona(db, reloj, solicitud, persona, responsable, "disponible", episodio.id)
    return efecto


def iniciar_limpieza(db, reloj, solicitud, persona, recurso, episodio) -> Efecto:
    if recurso is None:
        return _rechazo(db, reloj, solicitud, persona, "Hay que indicar la habitación o el quirófano.", None, None)
    gemelo = _gemelo(db, recurso)
    episodio_id = gemelo.episodio_id or (episodio.id if episodio else None)
    ahora = reloj.ahora()

    def mutar(estado: GemeloEstado) -> None:
        estado.responsable_id = persona.id
        detalle = dict(estado.detalle or {})
        detalle["limpieza_inicio"] = ahora.isoformat()
        estado.detalle = detalle

    texto = f"{persona.nombre} inicia la limpieza de {recurso.codigo}."
    return _primario(db, reloj, solicitud, persona, recurso, "en_limpieza", episodio_id, texto, mutar=mutar)


def cerrar_limpieza(db, reloj, solicitud, persona, recurso, episodio) -> Efecto:
    if recurso is None:
        return _rechazo(db, reloj, solicitud, persona, "Hay que indicar qué limpieza se cierra.", None, None)
    area = _area(db, recurso)
    destino = "pendiente_inspeccion" if area and area.exige_inspeccion and recurso.tipo == "cama" else "disponible"
    gemelo = _gemelo(db, recurso)
    episodio_id = gemelo.episodio_id or (episodio.id if episodio else solicitud.episodio_id)

    def mutar(estado: GemeloEstado) -> None:
        estado.responsable_id = None
        estado.disponible_estimada = None
        detalle = dict(estado.detalle or {})
        detalle.pop("limpieza_inicio", None)
        if destino == "disponible":
            detalle.pop("prioridad", None)
        estado.detalle = detalle

    if destino == "pendiente_inspeccion":
        texto = f"{persona.nombre} cierra la limpieza de {recurso.codigo}. Queda pendiente de inspección."
    else:
        texto = f"{persona.nombre} cierra la limpieza de {recurso.codigo}. El recurso vuelve a estar disponible."
    return _primario(db, reloj, solicitud, persona, recurso, destino, episodio_id, texto, mutar=mutar)


def validar_limpieza(db, reloj, solicitud, persona, recurso, episodio) -> Efecto:
    if recurso is None:
        return _rechazo(db, reloj, solicitud, persona, "Hay que indicar el recurso a validar.", None, None)
    gemelo = _gemelo(db, recurso)

    def mutar(estado: GemeloEstado) -> None:
        detalle = dict(estado.detalle or {})
        detalle.pop("prioridad", None)
        estado.detalle = detalle
        estado.responsable_id = None

    texto = f"{persona.nombre} valida {recurso.codigo}. Vuelve a la oferta."
    return _primario(
        db, reloj, solicitud, persona, recurso, "disponible",
        gemelo.episodio_id, texto, mutar=mutar,
    )


def iniciar_mantenimiento(db, reloj, solicitud, persona, recurso, episodio) -> Efecto:
    if recurso is None:
        return _rechazo(db, reloj, solicitud, persona, "Hay que indicar el recurso.", None, None)
    gemelo = _gemelo(db, recurso)
    motivo_texto = solicitud.datos.get("motivo") or "mantenimiento"

    def mutar(estado: GemeloEstado) -> None:
        detalle = dict(estado.detalle or {})
        detalle["mantenimiento"] = motivo_texto
        estado.detalle = detalle

    texto = f"{persona.nombre} inicia el mantenimiento de {recurso.codigo}. Sale de la oferta. Motivo: {motivo_texto}."
    return _primario(
        db, reloj, solicitud, persona, recurso, "en_mantenimiento",
        gemelo.episodio_id, texto, mutar=mutar,
    )


def cerrar_mantenimiento(db, reloj, solicitud, persona, recurso, episodio) -> Efecto:
    if recurso is None:
        return _rechazo(db, reloj, solicitud, persona, "Hay que indicar el recurso.", None, None)
    area = _area(db, recurso)
    destino = "pendiente_inspeccion" if area and area.exige_inspeccion and recurso.tipo == "cama" else "disponible"
    gemelo = _gemelo(db, recurso)

    def mutar(estado: GemeloEstado) -> None:
        detalle = dict(estado.detalle or {})
        detalle.pop("mantenimiento", None)
        estado.detalle = detalle

    texto = f"{persona.nombre} cierra el mantenimiento de {recurso.codigo} y lo devuelve según la regla del área."
    return _primario(db, reloj, solicitud, persona, recurso, destino, gemelo.episodio_id, texto, mutar=mutar)


def programar_cirugia(db, reloj, solicitud, persona, recurso, episodio) -> Efecto:
    datos = solicitud.datos
    quirofano = recurso or _recurso_codigo(db, solicitud.hospital_id, datos.get("quirofano_codigo"))
    if quirofano is None or quirofano.tipo != "quirofano":
        return _rechazo(db, reloj, solicitud, persona, "Hay que indicar un quirófano disponible.", recurso, None)
    cirujano = db.get(Persona, datos.get("cirujano_id"))
    if cirujano is None:
        return _rechazo(db, reloj, solicitud, persona, "La programación necesita un cirujano.", quirofano, None)
    episodio = episodio or (db.get(Episodio, datos.get("episodio_id")) if datos.get("episodio_id") else None)
    inicio = datos.get("inicio")
    if isinstance(inicio, str):
        inicio = datetime.fromisoformat(inicio)
    if inicio is None:
        inicio = reloj.ahora()
    duracion = int(datos.get("duracion_minutos") or 60)
    fin = inicio + timedelta(minutes=duracion)
    anestesiologo_id = datos.get("anestesiologo_id")

    def mutar(estado: GemeloEstado) -> None:
        detalle = dict(estado.detalle or {})
        detalle["cirujano_id"] = cirujano.id
        estado.detalle = detalle
        if episodio is not None:
            estado.episodio_id = episodio.id
            estado.alias_paciente = episodio.alias_paciente

    texto = (
        f"Se programa cirugía en {quirofano.codigo} para {cirujano.nombre}, "
        f"inicio {inicio.strftime('%H:%M')}, duración {duracion} minutos."
    )
    efecto = _primario(
        db, reloj, solicitud, persona, quirofano, "programado",
        episodio.id if episodio else None, texto, mutar=mutar,
    )
    if efecto.resultado != "aplicado":
        return efecto
    programa = ProgramacionCirugia(
        id=nuevo_id(),
        hospital_id=solicitud.hospital_id,
        episodio_id=episodio.id if episodio else None,
        quirofano_id=quirofano.id,
        cirujano_id=cirujano.id,
        anestesiologo_id=anestesiologo_id,
        inicio_previsto=inicio,
        fin_previsto=fin,
        duracion_minutos=duracion,
        estado="programada",
    )
    db.add(programa)
    if episodio is not None:
        episodio.quirofano_id = quirofano.id
    _mover_persona(db, reloj, solicitud, persona, cirujano.id, "asignado", episodio.id if episodio else None)
    if anestesiologo_id:
        _mover_persona(db, reloj, solicitud, persona, anestesiologo_id, "asignado", episodio.id if episodio else None)
    db.flush()
    return efecto


def _programa(db, quirofano_id: str) -> ProgramacionCirugia | None:
    return (
        db.query(ProgramacionCirugia)
        .filter(
            ProgramacionCirugia.quirofano_id == quirofano_id,
            ProgramacionCirugia.estado.in_(["programada", "en_curso"]),
        )
        .order_by(ProgramacionCirugia.inicio_previsto.desc())
        .first()
    )


def iniciar_cirugia(db, reloj, solicitud, persona, recurso, episodio) -> Efecto:
    if recurso is None or recurso.tipo != "quirofano":
        return _rechazo(db, reloj, solicitud, persona, "La cirugía se inicia en un quirófano.", recurso, None)
    programa = _programa(db, recurso.id)
    if programa is None or programa.cirujano_id != persona.id:
        return _rechazo(db, reloj, solicitud, persona, "El quirófano no tiene una cirugía asignada a esta persona.", recurso, None)
    episodio = db.get(Episodio, programa.episodio_id) if programa.episodio_id else episodio
    episodio_id = episodio.id if episodio else None

    def mutar(estado: GemeloEstado) -> None:
        detalle = dict(estado.detalle or {})
        detalle["programacion_id"] = programa.id
        estado.detalle = detalle
        estado.responsable_id = persona.id
        if episodio is not None:
            estado.episodio_id = episodio.id
            estado.alias_paciente = episodio.alias_paciente

    texto = (
        f"{persona.nombre} confirma el inicio con credencial. "
        f"El quirófano {recurso.codigo} pasa a en cirugía y quien opera pasa a en cirugía."
    )
    efecto = _primario(db, reloj, solicitud, persona, recurso, "en_cirugia", episodio_id, texto, mutar=mutar)
    if efecto.resultado != "aplicado":
        return efecto
    programa.estado = "en_curso"
    _mover_persona(db, reloj, solicitud, persona, persona.id, "en_cirugia", episodio_id)
    _mover_persona(db, reloj, solicitud, persona, programa.anestesiologo_id, "en_cirugia", episodio_id)
    return efecto


def cerrar_cirugia(db, reloj, solicitud, persona, recurso, episodio) -> Efecto:
    if recurso is None or recurso.tipo != "quirofano":
        return _rechazo(db, reloj, solicitud, persona, "Hay que indicar el quirófano.", recurso, None)
    programa = _programa(db, recurso.id)
    if programa is None or programa.cirujano_id != persona.id:
        return _rechazo(db, reloj, solicitud, persona, "No hay una cirugía en curso de esta persona en el quirófano.", recurso, None)
    episodio = db.get(Episodio, programa.episodio_id) if programa.episodio_id else episodio
    episodio_id = episodio.id if episodio else None
    hospital = _hospital(db, solicitud.hospital_id)
    minutos = hospital.minutos_limpieza_quirofano
    estimada = reloj.ahora() + timedelta(minutes=minutos)
    cirujano_id = programa.cirujano_id
    anestesiologo_id = programa.anestesiologo_id

    def mutar(estado: GemeloEstado) -> None:
        estado.disponible_estimada = estimada
        estado.responsable_id = None

    texto = f"{persona.nombre} registra el fin. El quirófano {recurso.codigo} pasa a en limpieza."
    nota = (
        f"Ventana de limpieza configurada en {minutos} minutos. "
        f"Próxima disponibilidad estimada del quirófano a las {estimada.strftime('%H:%M')}. "
        "Es una estimación operativa, no un hecho consumado."
    )
    efecto = _primario(
        db, reloj, solicitud, persona, recurso, "en_limpieza", episodio_id, texto, mutar=mutar, nota=nota,
    )
    if efecto.resultado != "aplicado":
        return efecto
    programa.estado = "cerrada"
    _mover_persona(db, reloj, solicitud, persona, cirujano_id, "asignado", episodio_id)
    _mover_persona(db, reloj, solicitud, persona, anestesiologo_id, "asignado", episodio_id)
    return efecto


def confirmar_anestesia(db, reloj, solicitud, persona, recurso, episodio) -> Efecto:
    if recurso is None or recurso.tipo != "quirofano":
        return _rechazo(db, reloj, solicitud, persona, "Hay que indicar el quirófano.", recurso, None)
    programa = _programa(db, recurso.id)
    if programa is None or programa.anestesiologo_id != persona.id:
        return _rechazo(db, reloj, solicitud, persona, "Esta persona no está asignada como anestesiólogo.", recurso, None)
    episodio_id = programa.episodio_id
    texto = f"{persona.nombre} confirma disponibilidad para la cirugía programada en {recurso.codigo}."
    efecto = _primario(db, reloj, solicitud, persona, recurso, "programado", episodio_id, texto)
    if efecto.resultado == "aplicado":
        _mover_persona(db, reloj, solicitud, persona, persona.id, "asignado", episodio_id)
    return efecto


def iniciar_anestesia(db, reloj, solicitud, persona, recurso, episodio) -> Efecto:
    if recurso is None or recurso.tipo != "quirofano":
        return _rechazo(db, reloj, solicitud, persona, "Hay que indicar el quirófano.", recurso, None)
    programa = _programa(db, recurso.id)
    if programa is None or programa.anestesiologo_id != persona.id:
        return _rechazo(db, reloj, solicitud, persona, "Esta persona no está asignada como anestesiólogo.", recurso, None)
    texto = f"{persona.nombre} inicia su participación en {recurso.codigo}."
    efecto = _primario(db, reloj, solicitud, persona, recurso, "en_cirugia", programa.episodio_id, texto)
    if efecto.resultado == "aplicado":
        _mover_persona(db, reloj, solicitud, persona, persona.id, "en_cirugia", programa.episodio_id)
    return efecto


def cerrar_anestesia(db, reloj, solicitud, persona, recurso, episodio) -> Efecto:
    if recurso is None:
        return _rechazo(db, reloj, solicitud, persona, "Hay que indicar el quirófano.", None, None)
    texto = f"{persona.nombre} cierra su participación en {recurso.codigo}."
    gemelo = _gemelo(db, recurso)
    efecto = _evento_sin_gemelo(db, reloj, solicitud, persona, gemelo.episodio_id, texto, "hecho")
    _mover_persona(db, reloj, solicitud, persona, persona.id, "asignado", gemelo.episodio_id)
    return efecto


def _episodio_clinico(db, solicitud, episodio, recurso):
    episodio = episodio or _episodio_de(db, solicitud)
    if episodio is None and recurso is not None:
        gemelo = _gemelo(db, recurso)
        if gemelo and gemelo.episodio_id:
            episodio = db.get(Episodio, gemelo.episodio_id)
    return episodio


def registrar_tratamiento(db, reloj, solicitud, persona, recurso, episodio) -> Efecto:
    episodio = _episodio_clinico(db, solicitud, episodio, recurso)
    if episodio is None or episodio.estado == "cerrado":
        return _rechazo(db, reloj, solicitud, persona, "No hay un episodio abierto para registrar el tratamiento.", recurso, None)
    nombre = (solicitud.datos.get("nombre") or "").strip()
    detalle = (solicitud.datos.get("detalle") or "").strip()
    if not nombre:
        return _rechazo(db, reloj, solicitud, persona, "El tratamiento necesita un nombre.", recurso, episodio.id)
    texto = f"{persona.nombre} registra el tratamiento «{nombre}» de {episodio.alias_paciente}."
    if detalle:
        texto += f" {detalle}"
    efecto = _evento_sin_gemelo(db, reloj, solicitud, persona, episodio.id, texto, "hecho", {"nombre": nombre, "detalle": detalle})
    return efecto


def registrar_procedimiento(db, reloj, solicitud, persona, recurso, episodio) -> Efecto:
    episodio = _episodio_clinico(db, solicitud, episodio, recurso)
    if episodio is None or episodio.estado == "cerrado":
        return _rechazo(db, reloj, solicitud, persona, "No hay un episodio abierto para registrar el procedimiento.", recurso, None)
    nombre = (solicitud.datos.get("nombre") or "").strip()
    detalle = (solicitud.datos.get("detalle") or "").strip()
    if not nombre:
        return _rechazo(db, reloj, solicitud, persona, "El procedimiento necesita un nombre.", recurso, episodio.id)
    texto = f"{persona.nombre} registra el procedimiento «{nombre}» de {episodio.alias_paciente}."
    if detalle:
        texto += f" {detalle}"
    efecto = _evento_sin_gemelo(db, reloj, solicitud, persona, episodio.id, texto, "hecho", {"nombre": nombre, "detalle": detalle})
    return efecto


def registrar_consideracion(db, reloj, solicitud, persona, recurso, episodio) -> Efecto:
    episodio = episodio or _episodio_de(db, solicitud)
    if episodio is None or episodio.estado == "cerrado":
        return _rechazo(db, reloj, solicitud, persona, "No hay un episodio abierto para anotar.", recurso, None)
    texto_nota = (solicitud.datos.get("texto") or "").strip()
    if not texto_nota:
        return _rechazo(db, reloj, solicitud, persona, "La consideración no puede ir vacía.", recurso, episodio.id)
    if solicitud.datos.get("prolonga"):
        episodio.prolonga = True
    texto = f"{persona.nombre} registra una consideración: {texto_nota}"
    return _evento_sin_gemelo(
        db, reloj, solicitud, persona, episodio.id, texto, "hecho",
        {"prolonga": bool(solicitud.datos.get("prolonga"))},
    )


def indicar_alta(db, reloj, solicitud, persona, recurso, episodio) -> Efecto:
    if recurso is None or recurso.tipo != "cama":
        return _rechazo(db, reloj, solicitud, persona, "El alta indicada se asocia a la cama ocupada.", recurso, None)
    gemelo = _gemelo(db, recurso)
    episodio = db.get(Episodio, gemelo.episodio_id) if gemelo.episodio_id else episodio
    if episodio is None:
        return _rechazo(db, reloj, solicitud, persona, "La cama no tiene un episodio.", recurso, None)
    episodio.alta_indicada_en = reloj.ahora()
    texto = (
        f"El sistema de origen indica alta operativa para {episodio.alias_paciente} en {recurso.codigo}. "
        "La cama sigue ocupada: el egreso todavía no está declarado."
    )
    return _primario(db, reloj, solicitud, persona, recurso, "ocupada", episodio.id, texto)


def ingreso_origen(db, reloj, solicitud, persona, recurso, episodio) -> Efecto:
    datos = solicitud.datos
    alias = (datos.get("alias") or "").strip()
    identificador = (datos.get("identificador") or "").strip()
    servicio = datos.get("servicio") or "medicina_interna"
    motivo = datos.get("motivo_operativo") or servicio.replace("_", " ")
    if not alias or not identificador:
        return _rechazo(db, reloj, solicitud, persona, "El ingreso de origen no trae paciente.", recurso, None)
    cama = recurso or _recurso_codigo(db, solicitud.hospital_id, datos.get("cama_codigo"))
    avalada = bool(datos.get("orden_clinica"))
    if cama is not None:
        if not avalada:
            return _rechazo(
                db, reloj, solicitud, persona,
                "El origen trae una cama, pero no una orden clínica. No se ocupa.",
                cama, None,
            )
        gemelo = _gemelo(db, cama)
        if gemelo.estado != "disponible":
            return _rechazo(
                db, reloj, solicitud, persona,
                f"La cama {cama.codigo} no está disponible. El ingreso queda sin ocupar el recurso.",
                cama, None,
            )
    nuevo = _abrir_episodio(
        db, reloj, solicitud, alias, identificador, servicio, motivo, avalada and cama is None,
        datos.get("episodio_id"),
    )
    if cama is None:
        texto = f"Ingreso de origen. Paciente {nuevo.alias_paciente}. Se abre el episodio {nuevo.id}."
        return _evento_sin_gemelo(db, reloj, solicitud, persona, nuevo.id, texto, "hecho")
    ahora = reloj.ahora()

    def mutar(estado: GemeloEstado) -> None:
        estado.episodio_id = nuevo.id
        estado.alias_paciente = nuevo.alias_paciente
        estado.ocupada_desde = ahora

    texto = (
        f"Ingreso de origen de {nuevo.alias_paciente}. Episodio {nuevo.id}. "
        f"La cama {cama.codigo} pasa a ocupada."
    )
    efecto = _primario(db, reloj, solicitud, persona, cama, "ocupada", nuevo.id, texto, mutar=mutar)
    if efecto.resultado == "aplicado":
        nuevo.estado = "hospitalizado"
        nuevo.avalada = True
        nuevo.cama_id = cama.id
        nuevo.area_id = cama.area_id
        if cama.tipo_cama:
            nuevo.tipo_cama = cama.tipo_cama
    return efecto


def priorizar_limpieza(db, reloj, solicitud, persona, recurso, episodio) -> Efecto:
    codigos = list(solicitud.datos.get("codigos") or [])
    if recurso is not None and recurso.codigo not in codigos:
        codigos.insert(0, recurso.codigo)
    if not codigos:
        return _rechazo(db, reloj, solicitud, persona, "No hay camas para priorizar.", recurso, None)
    camas = []
    for orden, codigo in enumerate(codigos, start=1):
        cama = _recurso_codigo(db, solicitud.hospital_id, codigo)
        if cama is None:
            return _rechazo(db, reloj, solicitud, persona, f"No existe el recurso {codigo}.", recurso, None)
        camas.append((orden, cama))
    primero = camas[0][1]
    gemelo = _gemelo(db, primero)
    episodio_id = gemelo.episodio_id

    def mutar_primero(estado: GemeloEstado) -> None:
        detalle = dict(estado.detalle or {})
        detalle["prioridad"] = 1
        estado.detalle = detalle

    nombres = ", ".join(cama.codigo for _, cama in camas)
    texto = f"{persona.nombre} prioriza la limpieza de {nombres}. El estado de la cama no cambia por esta marca."
    efecto = _primario(
        db, reloj, solicitud, persona, primero, gemelo.estado, episodio_id, texto, mutar=mutar_primero,
    )
    if efecto.resultado != "aplicado":
        return efecto
    for orden, cama in camas[1:]:
        estado = _gemelo(db, cama)
        if not transicion_permitida(db, cama.hospital_id, cama.tipo, "priorizar_limpieza", estado.estado, estado.estado):
            continue

        def mutar(gemelo, orden=orden):
            detalle = dict(gemelo.detalle or {})
            detalle["prioridad"] = orden
            gemelo.detalle = detalle

        cambiar_gemelo(
            db, reloj,
            solicitud_id=f"{solicitud.solicitud_id}:prio:{cama.id}",
            recurso=cama,
            estado_nuevo=estado.estado,
            autor_tipo="persona",
            autor_id=persona.id,
            autor_nombre=persona.nombre,
            fuente=solicitud.fuente,
            dispositivo_id=solicitud.dispositivo_id,
            tipo="priorizar_limpieza",
            episodio_id=estado.episodio_id,
            mutar=mutar,
        )
    return efecto


def abrir_contingencia(db, reloj, solicitud, persona, recurso, episodio) -> Efecto:
    camas = (
        db.query(Recurso)
        .filter_by(hospital_id=solicitud.hospital_id, tipo="cama", es_contingencia=True, contingencia_abierta=False, activa=True)
        .order_by(Recurso.codigo)
        .all()
    )
    if not camas:
        return _rechazo(db, reloj, solicitud, persona, "No hay camas de contingencia cerradas.", recurso, None)
    primera = camas[0]

    def mutar(estado: GemeloEstado) -> None:
        detalle = dict(estado.detalle or {})
        detalle["contingencia"] = "abierta"
        estado.detalle = detalle

    texto = f"{persona.nombre} abre {len(camas)} camas de contingencia. Entran a la oferta."
    efecto = _primario(db, reloj, solicitud, persona, primera, "disponible", None, texto, mutar=mutar)
    if efecto.resultado != "aplicado":
        return efecto
    primera.contingencia_abierta = True
    for cama in camas[1:]:
        estado = _gemelo(db, cama)
        if estado.estado != "bloqueada":
            continue
        cambiar_gemelo(
            db, reloj,
            solicitud_id=f"{solicitud.solicitud_id}:cont:{cama.id}",
            recurso=cama,
            estado_nuevo="disponible",
            autor_tipo="persona",
            autor_id=persona.id,
            autor_nombre=persona.nombre,
            fuente=solicitud.fuente,
            dispositivo_id=solicitud.dispositivo_id,
            tipo="abrir_contingencia",
            episodio_id=None,
        )
        cama.contingencia_abierta = True
    return efecto


def liberar_reserva(db, reloj, solicitud, persona, recurso, episodio) -> Efecto:
    if recurso is None:
        return _rechazo(db, reloj, solicitud, persona, "Hay que indicar la cama.", None, None)
    gemelo = _gemelo(db, recurso)
    episodio = db.get(Episodio, gemelo.episodio_id) if gemelo.episodio_id else episodio

    def mutar(estado: GemeloEstado) -> None:
        estado.episodio_id = None
        estado.alias_paciente = None

    efecto = _primario(
        db, reloj, solicitud, persona, recurso, "disponible",
        episodio.id if episodio else None,
        f"{persona.nombre} libera la reserva de {recurso.codigo}.",
        mutar=mutar,
    )
    if efecto.resultado == "aplicado" and episodio is not None and episodio.estado == "reservado":
        episodio.estado = "esperando_cama"
        episodio.cama_id = None
    return efecto


def bloquear_cama(db, reloj, solicitud, persona, recurso, episodio) -> Efecto:
    if recurso is None or recurso.tipo != "cama":
        return _rechazo(db, reloj, solicitud, persona, "Hay que indicar la cama.", recurso, None)
    motivo = solicitud.datos.get("motivo") or "bloqueo operativo"
    gemelo = _gemelo(db, recurso)
    texto = f"{persona.nombre} bloquea {recurso.codigo}. Motivo: {motivo}."
    return _primario(db, reloj, solicitud, persona, recurso, "bloqueada", gemelo.episodio_id, texto)


def desbloquear_cama(db, reloj, solicitud, persona, recurso, episodio) -> Efecto:
    if recurso is None or recurso.tipo != "cama":
        return _rechazo(db, reloj, solicitud, persona, "Hay que indicar la cama.", recurso, None)
    texto = f"{persona.nombre} devuelve {recurso.codigo} a disponible."
    return _primario(db, reloj, solicitud, persona, recurso, "disponible", None, texto)


def compensar(db, reloj, solicitud, persona, recurso, episodio) -> Efecto:
    if recurso is None:
        return _rechazo(db, reloj, solicitud, persona, "La corrección necesita un recurso.", None, None)
    destino = solicitud.datos.get("estado_destino")
    if not destino:
        return _rechazo(db, reloj, solicitud, persona, "Hay que indicar el estado correcto.", recurso, None)
    gemelo = _gemelo(db, recurso)
    episodio_id = gemelo.episodio_id or (episodio.id if episodio else None)
    referencia = solicitud.datos.get("evento_origen_id")
    texto = (
        f"{persona.nombre} registra una corrección: {recurso.codigo} pasa de {gemelo.estado} a {destino}. "
        "El tramo anterior permanece."
    )
    efecto = _primario(
        db, reloj, solicitud, persona, recurso, destino, episodio_id, texto,
        mutar=None,
    )
    if efecto.resultado == "aplicado" and referencia:
        efecto.texto += f" Corrige el evento {referencia}."
    return efecto


def incorporar_censo(db, reloj, solicitud, persona, recurso, episodio) -> Efecto:
    lecturas = solicitud.datos.get("camas") or []
    diferencias = 0
    for lectura in lecturas:
        cama = _recurso_codigo(db, solicitud.hospital_id, lectura.get("codigo"))
        if cama is None:
            continue
        gemelo = _gemelo(db, cama)
        externo = lectura.get("estado") or ""
        if externo and externo != gemelo.estado:
            diferencias += 1
            db.add(
                ConflictoFuente(
                    id=nuevo_id(),
                    hospital_id=solicitud.hospital_id,
                    conector_tipo="db2",
                    recurso_id=cama.id,
                    estado_local=gemelo.estado,
                    estado_externo=externo,
                    ocurrido_en=reloj.ahora(),
                    resuelto=False,
                    nota="La lectura no pisa el estado local.",
                )
            )
    db.flush()
    texto = (
        f"Censo incorporado. {len(lecturas)} camas leídas, {diferencias} diferencias "
        "dejadas para revisión. Ningún gemelo se movió."
    )
    return _evento_sin_gemelo(db, reloj, solicitud, persona, None, texto, "hecho", {"diferencias": diferencias})


def equipo_visto(db, reloj, solicitud, persona, recurso, episodio) -> Efecto:
    equipo = recurso or _recurso_codigo(db, solicitud.hospital_id, solicitud.datos.get("equipo_codigo"))
    if equipo is None or equipo.tipo != "equipo":
        return _rechazo(db, reloj, solicitud, persona, "Hay que indicar el equipo.", recurso, None)
    area_codigo = solicitud.datos.get("area_codigo")
    area = db.query(Area).filter_by(hospital_id=solicitud.hospital_id, codigo=area_codigo).one_or_none() if area_codigo else None
    gemelo = _gemelo(db, equipo)
    if gemelo.estado != "disponible":
        db.add(
            ConflictoFuente(
                id=nuevo_id(),
                hospital_id=solicitud.hospital_id,
                conector_tipo="ble",
                recurso_id=equipo.id,
                estado_local=gemelo.estado,
                estado_externo="visto",
                ocurrido_en=reloj.ahora(),
                resuelto=False,
                nota="Aviso de ubicación sin cambiar un equipo que no está libre.",
            )
        )
        db.flush()
        texto = f"Aviso BLE de {equipo.codigo} sin moverlo: está {gemelo.estado}."
        return _evento_sin_gemelo(db, reloj, solicitud, persona, None, texto, "hecho")
    if area is not None:
        equipo.area_id = area.id
    donde = area.nombre if area else "un área no indicada"
    texto = f"Equipo {equipo.codigo} visto en {donde}."
    return _primario(db, reloj, solicitud, persona, equipo, "disponible", None, texto)


# --- Recorrido del paciente --------------------------------------------------------------

def _obstaculo_hito(db, solicitud, episodio: Episodio | None) -> str | None:
    if episodio is None:
        return "Hay que indicar el episodio del paciente."
    if episodio.estado == "cerrado":
        return "El episodio ya está cerrado."
    # El hito repetido lo rechaza el ciclo, con el catálogo del módulo recorrido: el núcleo no depende de él.
    return None


def registrar_llegada(db, reloj, solicitud, persona, recurso, episodio) -> Efecto:
    datos = solicitud.datos
    alias = (datos.get("alias") or "").strip()
    identificador = (datos.get("identificador") or "").strip()
    servicio = datos.get("servicio") or "medicina_interna"
    motivo = datos.get("motivo_operativo") or servicio.replace("_", " ")
    if not alias or not identificador:
        return _rechazo(db, reloj, solicitud, persona, "La llegada necesita el alias y el identificador.", recurso, None)
    abierto = (
        db.query(Episodio)
        .join(Paciente, Paciente.id == Episodio.paciente_id)
        .filter(
            Episodio.hospital_id == solicitud.hospital_id,
            Paciente.identificador == identificador,
            Episodio.estado != "cerrado",
        )
        .first()
    )
    if abierto is not None:
        return _rechazo(
            db, reloj, solicitud, persona,
            f"El paciente ya tiene el episodio {abierto.id} abierto.", recurso, abierto.id,
        )
    nuevo = _abrir_episodio(
        db, reloj, solicitud, alias, identificador, servicio, motivo, False, datos.get("episodio_id"), reusar=False,
    )
    nuevo.estado = "en_porteria"
    texto = f"Llega {nuevo.alias_paciente} por portería. Se abre el episodio {nuevo.id}."
    return _evento_sin_gemelo(db, reloj, solicitud, persona, nuevo.id, texto, "hecho")


def _hito_sin_gemelo(texto_de):
    def manejador(db, reloj, solicitud, persona, recurso, episodio) -> Efecto:
        episodio = episodio or _episodio_de(db, solicitud)
        motivo = _obstaculo_hito(db, solicitud, episodio)
        if motivo:
            return _rechazo(db, reloj, solicitud, persona, motivo, recurso, episodio.id if episodio else None)
        texto = texto_de(persona, episodio, solicitud)
        return _evento_sin_gemelo(
            db, reloj, solicitud, persona, episodio.id, texto, "hecho",
            {k: solicitud.datos[k] for k in ("destino",) if solicitud.datos.get(k)},
        )

    return manejador


ingresar_preparacion = _hito_sin_gemelo(
    lambda persona, ep, _s: f"{ep.alias_paciente} ingresa a la sala de preparación. Registra {persona.nombre}."
)
ingresar_recuperacion = _hito_sin_gemelo(
    lambda persona, ep, _s: f"{ep.alias_paciente} ingresa a recuperación. Registra {persona.nombre}."
)
emitir_boleta_salida = _hito_sin_gemelo(
    lambda persona, ep, _s: f"{persona.nombre} emite la boleta de salida del episodio {ep.id}."
)
verificar_facturacion = _hito_sin_gemelo(
    lambda persona, ep, _s: f"{persona.nombre} verifica la facturación del episodio {ep.id}."
)
egreso_enfermeria = _hito_sin_gemelo(
    lambda persona, ep, _s: f"{persona.nombre} registra el egreso de enfermería de {ep.alias_paciente}."
)
iniciar_traslado = _hito_sin_gemelo(
    lambda persona, ep, _s: f"{persona.nombre} inicia el traslado de {ep.alias_paciente} hacia la salida."
)


def salir_recuperacion(db, reloj, solicitud, persona, recurso, episodio) -> Efecto:
    destino = solicitud.datos.get("destino")
    if destino not in {"ambulatorio", "hospitalizacion"}:
        return _rechazo(
            db, reloj, solicitud, persona,
            "La salida de recuperación indica el destino: ambulatorio u hospitalización.",
            recurso, episodio.id if episodio else solicitud.episodio_id,
        )
    legible = "salida ambulatoria" if destino == "ambulatorio" else "hospitalización"
    return _hito_sin_gemelo(
        lambda p, ep, _s: f"{ep.alias_paciente} sale de recuperación hacia {legible}. Registra {p.nombre}."
    )(db, reloj, solicitud, persona, recurso, episodio)


def registrar_alta_medica(db, reloj, solicitud, persona, recurso, episodio) -> Efecto:
    episodio = episodio or _episodio_de(db, solicitud)
    motivo = _obstaculo_hito(db, solicitud, episodio)
    if motivo:
        return _rechazo(db, reloj, solicitud, persona, motivo, recurso, episodio.id if episodio else None)
    if episodio.alta_indicada_en is None:
        episodio.alta_indicada_en = reloj.ahora()
    texto = (
        f"{persona.nombre} declara el alta médica de {episodio.alias_paciente}. "
        "La salida física todavía no está registrada."
    )
    return _evento_sin_gemelo(db, reloj, solicitud, persona, episodio.id, texto, "hecho")


def registrar_salida(db, reloj, solicitud, persona, recurso, episodio) -> Efecto:
    episodio = episodio or _episodio_de(db, solicitud)
    motivo = _obstaculo_hito(db, solicitud, episodio)
    if motivo:
        return _rechazo(db, reloj, solicitud, persona, motivo, recurso, episodio.id if episodio else None)
    if episodio.estado == "hospitalizado" and episodio.cama_id:
        cama = db.get(Recurso, episodio.cama_id)
        texto = (
            f"{episodio.alias_paciente} sale de la clínica. La cama {cama.codigo if cama else ''} "
            "se libera con el registro del egreso."
        )
    else:
        episodio.estado = "cerrado"
        episodio.cerrado_en = reloj.ahora()
        texto = f"{episodio.alias_paciente} sale de la clínica. El episodio {episodio.id} se cierra."
    return _evento_sin_gemelo(db, reloj, solicitud, persona, episodio.id, texto, "hecho")


def _quirofano_del(db, solicitud, recurso, episodio, estados) -> tuple[Recurso | None, Episodio | None]:
    if recurso is not None and recurso.tipo == "quirofano":
        quirofano = recurso
    elif episodio is not None:
        programa = (
            db.query(ProgramacionCirugia)
            .filter(ProgramacionCirugia.episodio_id == episodio.id, ProgramacionCirugia.estado.in_(estados))
            .order_by(ProgramacionCirugia.inicio_previsto.desc())
            .first()
        )
        quirofano = db.get(Recurso, programa.quirofano_id) if programa else None
    else:
        quirofano = None
    if episodio is None and quirofano is not None:
        gemelo = _gemelo(db, quirofano)
        episodio = db.get(Episodio, gemelo.episodio_id) if gemelo.episodio_id else None
    return quirofano, episodio


def ingresar_quirofano(db, reloj, solicitud, persona, recurso, episodio) -> Efecto:
    episodio = episodio or _episodio_de(db, solicitud)
    quirofano, episodio = _quirofano_del(db, solicitud, recurso, episodio, ["programada"])
    if quirofano is None:
        return _rechazo(db, reloj, solicitud, persona, "No hay un quirófano programado para el episodio.", recurso, None)
    motivo = _obstaculo_hito(db, solicitud, episodio)
    if motivo:
        return _rechazo(db, reloj, solicitud, persona, motivo, quirofano, episodio.id if episodio else None)
    texto = (
        f"{episodio.alias_paciente} entra al quirófano {quirofano.codigo}. "
        "El quirófano pasa de programado a en preparación."
    )
    return _primario(db, reloj, solicitud, persona, quirofano, "en_preparacion", episodio.id, texto)


def salir_quirofano(db, reloj, solicitud, persona, recurso, episodio) -> Efecto:
    episodio = episodio or _episodio_de(db, solicitud)
    quirofano, episodio = _quirofano_del(db, solicitud, recurso, episodio, ["cerrada"])
    if quirofano is None:
        return _rechazo(db, reloj, solicitud, persona, "No hay una cirugía cerrada para el episodio.", recurso, None)
    motivo = _obstaculo_hito(db, solicitud, episodio)
    if motivo:
        return _rechazo(db, reloj, solicitud, persona, motivo, quirofano, episodio.id if episodio else None)
    gemelo = _gemelo(db, quirofano)
    texto = f"{episodio.alias_paciente} sale del quirófano {quirofano.codigo}."
    return _primario(db, reloj, solicitud, persona, quirofano, gemelo.estado, episodio.id, texto)


_MANEJADORES = {
    "registrar_paciente": registrar_paciente,
    "avalar_hospitalizacion": avalar_hospitalizacion,
    "asignar_cama": asignar_cama,
    "confirmar_atencion": confirmar_atencion,
    "registrar_egreso": registrar_egreso,
    "iniciar_limpieza": iniciar_limpieza,
    "cerrar_limpieza": cerrar_limpieza,
    "validar_limpieza": validar_limpieza,
    "iniciar_mantenimiento": iniciar_mantenimiento,
    "cerrar_mantenimiento": cerrar_mantenimiento,
    "programar_cirugia": programar_cirugia,
    "iniciar_cirugia": iniciar_cirugia,
    "cerrar_cirugia": cerrar_cirugia,
    "confirmar_anestesia": confirmar_anestesia,
    "iniciar_anestesia": iniciar_anestesia,
    "cerrar_anestesia": cerrar_anestesia,
    "registrar_consideracion": registrar_consideracion,
    "registrar_tratamiento": registrar_tratamiento,
    "registrar_procedimiento": registrar_procedimiento,
    "indicar_alta": indicar_alta,
    "ingreso_origen": ingreso_origen,
    "priorizar_limpieza": priorizar_limpieza,
    "abrir_contingencia": abrir_contingencia,
    "liberar_reserva": liberar_reserva,
    "bloquear_cama": bloquear_cama,
    "desbloquear_cama": desbloquear_cama,
    "compensar": compensar,
    "incorporar_censo": incorporar_censo,
    "equipo_visto": equipo_visto,
    "registrar_llegada": registrar_llegada,
    "ingresar_preparacion": ingresar_preparacion,
    "ingresar_quirofano": ingresar_quirofano,
    "salir_quirofano": salir_quirofano,
    "ingresar_recuperacion": ingresar_recuperacion,
    "salir_recuperacion": salir_recuperacion,
    "registrar_alta_medica": registrar_alta_medica,
    "emitir_boleta_salida": emitir_boleta_salida,
    "verificar_facturacion": verificar_facturacion,
    "egreso_enfermeria": egreso_enfermeria,
    "iniciar_traslado": iniciar_traslado,
    "registrar_salida": registrar_salida,
}
