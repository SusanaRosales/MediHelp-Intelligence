from __future__ import annotations

from medihelp.errores import ErrorOperativo
from medihelp.historia.gemelo import asegurar_gemelo_paciente, id_recurso_paciente
from medihelp.historia.modelos import Procedimiento, Tratamiento
from medihelp.historia.pdf import construir_pdf
from medihelp.ids import nuevo_id
from medihelp.institucion.modelos import (
    AsignacionResponsabilidad,
    Hospital,
    Persona,
    Recurso,
    Responsabilidad,
)
from medihelp.nucleo.modelos import Episodio, Evento, GemeloEstado, Paciente
from medihelp.nucleo.reglas import CATALOGO
from medihelp.recorrido.modelos import HitoEpisodio
from medihelp.reporte.servicio import leer
from medihelp.tiempo import asegurar

ACCIONES_RFID_DEMO = (
    "iniciar_cirugia",
    "registrar_tratamiento",
    "registrar_procedimiento",
    "registrar_egreso",
)

ASIGNACIONES_HISTORIA: dict[str, list] = {
    "p-ramirez": [("registrar_tratamiento", "cirugia")],
    "p-ortiz": [("registrar_tratamiento", "medicina")],
    "p-fuentes": [("registrar_tratamiento", "uci")],
    "p-lozano": ["registrar_tratamiento"],
    "p-herrera": ["registrar_tratamiento", "registrar_procedimiento"],
    "p-perez": [("registrar_tratamiento", "cirugia"), ("registrar_procedimiento", "bloque"), ("registrar_procedimiento", "cirugia")],
    "p-mejia": [("registrar_tratamiento", "bloque"), ("registrar_procedimiento", "bloque")],
    "p-arango": [("registrar_tratamiento", "bloque"), ("registrar_procedimiento", "bloque")],
}


def registrar_tratamiento(db, reloj, episodio: Episodio, persona: Persona, nombre: str, detalle: str, evento_id: str | None) -> Tratamiento:
    fila = Tratamiento(
        id=nuevo_id(),
        hospital_id=episodio.hospital_id,
        paciente_id=episodio.paciente_id,
        episodio_id=episodio.id,
        nombre=nombre,
        detalle=detalle,
        autor_id=persona.id,
        autor_nombre=persona.nombre,
        ocurrido_en=reloj.ahora(),
        evento_id=evento_id,
    )
    db.add(fila)
    db.flush()
    return fila


def registrar_procedimiento(db, reloj, episodio: Episodio, persona: Persona, nombre: str, detalle: str, evento_id: str | None) -> Procedimiento:
    fila = Procedimiento(
        id=nuevo_id(),
        hospital_id=episodio.hospital_id,
        paciente_id=episodio.paciente_id,
        episodio_id=episodio.id,
        nombre=nombre,
        detalle=detalle,
        autor_id=persona.id,
        autor_nombre=persona.nombre,
        ocurrido_en=reloj.ahora(),
        evento_id=evento_id,
    )
    db.add(fila)
    db.flush()
    return fila


def _responsabilidades(db, hospital_id: str) -> dict[str, Responsabilidad]:
    filas = {fila.accion: fila for fila in db.query(Responsabilidad).filter_by(hospital_id=hospital_id)}
    for accion in CATALOGO:
        if accion.codigo in filas:
            continue
        fila = Responsabilidad(
            id=f"resp-{accion.codigo}" if db.get(Responsabilidad, f"resp-{accion.codigo}") is None else nuevo_id(),
            hospital_id=hospital_id,
            codigo=accion.codigo,
            descripcion=accion.descripcion,
            accion=accion.codigo,
            critica=accion.critica,
            exige_rfid=accion.exige_rfid,
            rostro_si_camara=accion.rostro_si_camara,
            activa=True,
        )
        db.add(fila)
        filas[accion.codigo] = fila
    db.flush()
    return filas


def asegurar_historia(db, hospital_id: str, ahora) -> None:
    if db.get(Hospital, hospital_id) is None:
        return
    responsabilidades = _responsabilidades(db, hospital_id)
    for codigo in ACCIONES_RFID_DEMO:
        fila = responsabilidades.get(codigo)
        if fila is not None:
            fila.exige_rfid = True
    from medihelp.institucion.modelos import Area

    areas = {area.codigo: area for area in db.query(Area).filter_by(hospital_id=hospital_id)}
    for persona_id, items in ASIGNACIONES_HISTORIA.items():
        if db.get(Persona, persona_id) is None:
            continue
        for item in items:
            accion, area = item if isinstance(item, tuple) else (item, None)
            responsabilidad = responsabilidades.get(accion)
            if responsabilidad is None:
                continue
            area_id = areas[area].id if area and area in areas else None
            ya = (
                db.query(AsignacionResponsabilidad)
                .filter_by(persona_id=persona_id, responsabilidad_id=responsabilidad.id, area_id=area_id)
                .first()
            )
            if ya is not None:
                continue
            db.add(
                AsignacionResponsabilidad(
                    id=nuevo_id(),
                    hospital_id=hospital_id,
                    persona_id=persona_id,
                    responsabilidad_id=responsabilidad.id,
                    area_id=area_id,
                    turno=None,
                    tipo_recurso=None,
                    vigencia_inicio=None,
                    vigencia_fin=None,
                    activa=True,
                )
            )
    from medihelp.reloj import RelojSistema

    class _Reloj:
        def ahora(self):
            return ahora

    reloj = _Reloj()
    del RelojSistema
    for paciente in db.query(Paciente).filter_by(hospital_id=hospital_id):
        episodio = (
            db.query(Episodio)
            .filter_by(paciente_id=paciente.id)
            .order_by(Episodio.abierto_en.desc())
            .first()
        )
        if db.get(Recurso, id_recurso_paciente(paciente.id)) is None:
            asegurar_gemelo_paciente(db, reloj, paciente, episodio)
    db.flush()


def _serial_tratamiento(fila: Tratamiento) -> dict:
    return {
        "id": fila.id,
        "episodio_id": fila.episodio_id,
        "nombre": fila.nombre,
        "detalle": fila.detalle,
        "autor": fila.autor_nombre,
        "ocurrido_en": fila.ocurrido_en,
    }


def _serial_procedimiento(fila: Procedimiento) -> dict:
    return {
        "id": fila.id,
        "episodio_id": fila.episodio_id,
        "nombre": fila.nombre,
        "detalle": fila.detalle,
        "autor": fila.autor_nombre,
        "ocurrido_en": fila.ocurrido_en,
    }


def listar_pacientes(db, hospital_id: str, q: str | None = None) -> list[dict]:
    busqueda = (q or "").strip().lower()
    filas = []
    for paciente in db.query(Paciente).filter_by(hospital_id=hospital_id).order_by(Paciente.alias):
        if busqueda and busqueda not in paciente.alias.lower() and busqueda not in paciente.identificador.lower():
            continue
        episodio = (
            db.query(Episodio)
            .filter_by(paciente_id=paciente.id)
            .order_by(Episodio.abierto_en.desc())
            .first()
        )
        gemelo = db.get(GemeloEstado, id_recurso_paciente(paciente.id))
        filas.append(
            {
                "paciente_id": paciente.id,
                "recurso_id": id_recurso_paciente(paciente.id),
                "codigo": paciente.identificador,
                "nombre": paciente.alias,
                "tipo": "paciente",
                "estado": gemelo.estado if gemelo else (episodio.estado if episodio else "registrado"),
                "estado_nombre": (gemelo.estado if gemelo else (episodio.estado if episodio else "registrado")).replace("_", " "),
                "area": None,
                "piso": None,
                "version": gemelo.version if gemelo else 1,
                "paciente": paciente.alias,
                "episodio_id": episodio.id if episodio else None,
            }
        )
    return filas


def ficha_paciente(db, paciente_id: str) -> dict:
    paciente = db.get(Paciente, paciente_id)
    if paciente is None:
        raise ErrorOperativo("No se encontró el paciente.")
    episodios = (
        db.query(Episodio)
        .filter_by(paciente_id=paciente.id)
        .order_by(Episodio.abierto_en)
        .all()
    )
    gemelo = db.get(GemeloEstado, id_recurso_paciente(paciente.id))
    tratamientos = (
        db.query(Tratamiento)
        .filter_by(paciente_id=paciente.id)
        .order_by(Tratamiento.ocurrido_en)
        .all()
    )
    procedimientos = (
        db.query(Procedimiento)
        .filter_by(paciente_id=paciente.id)
        .order_by(Procedimiento.ocurrido_en)
        .all()
    )
    ids = [episodio.id for episodio in episodios]
    eventos = []
    if ids:
        eventos = (
            db.query(Evento)
            .filter(Evento.episodio_id.in_(ids))
            .order_by(Evento.ocurrido_en, Evento.id)
            .all()
        )
    hitos = []
    if ids:
        hitos = (
            db.query(HitoEpisodio)
            .filter(HitoEpisodio.episodio_id.in_(ids))
            .order_by(HitoEpisodio.ocurrido_en)
            .all()
        )
    tramos = []
    for episodio in episodios:
        tramos.extend(leer(db, episodio.id))
    cama_por_episodio = {}
    for episodio in episodios:
        if episodio.cama_id:
            cama = db.get(Recurso, episodio.cama_id)
            cama_por_episodio[episodio.id] = cama.codigo if cama else None
    return {
        "paciente": {
            "id": paciente.id,
            "alias": paciente.alias,
            "identificador": paciente.identificador,
        },
        "gemelo": {
            "recurso_id": id_recurso_paciente(paciente.id),
            "estado": gemelo.estado if gemelo else (episodios[-1].estado if episodios else "registrado"),
            "version": gemelo.version if gemelo else 1,
            "episodio_id": gemelo.episodio_id if gemelo else (episodios[-1].id if episodios else None),
            "actualizado_en": gemelo.actualizado_en if gemelo else None,
            "cama_id": (gemelo.detalle or {}).get("cama_id") if gemelo else None,
        },
        "episodios": [
            {
                "id": episodio.id,
                "servicio": episodio.servicio,
                "estado": episodio.estado,
                "motivo_operativo": episodio.motivo_operativo,
                "abierto_en": episodio.abierto_en,
                "cerrado_en": episodio.cerrado_en,
                "cama": cama_por_episodio.get(episodio.id),
                "cama_id": episodio.cama_id,
            }
            for episodio in episodios
        ],
        "tratamientos": [_serial_tratamiento(fila) for fila in tratamientos],
        "procedimientos": [_serial_procedimiento(fila) for fila in procedimientos],
        "eventos": [
            {
                "id": evento.id,
                "episodio_id": evento.episodio_id,
                "ocurrido_en": evento.ocurrido_en,
                "autor": evento.autor_nombre,
                "accion": evento.tipo,
                "resultado": evento.resultado,
                "estado_anterior": evento.estado_anterior,
                "estado_nuevo": evento.estado_nuevo,
                "fuente": evento.fuente,
                "recurso_id": evento.recurso_id,
                "rfid_confirmada": bool((evento.carga or {}).get("rfid_confirmada")),
                "texto": next((tramo.texto for tramo in tramos if tramo.evento_id == evento.id), evento.motivo or ""),
                "recurso": None,
            }
            for evento in eventos
        ],
        "hitos": [
            {
                "episodio_id": hito.episodio_id,
                "codigo": hito.hito_codigo,
                "nombre": hito.hito_codigo.replace("_", " "),
                "ocurrido_en": asegurar(hito.ocurrido_en),
                "autor": hito.autor_nombre,
            }
            for hito in hitos
        ],
        "tramos": [
            {
                "episodio_id": tramo.episodio_id,
                "orden": tramo.orden,
                "ocurrido_en": tramo.ocurrido_en,
                "clase": tramo.clase,
                "autor": tramo.autor_nombre,
                "accion": tramo.accion,
                "texto": tramo.texto,
                "resultado": tramo.resultado,
            }
            for tramo in tramos
        ],
    }


def historia_pdf(db, reloj, paciente_id: str) -> tuple[bytes, str]:
    historia = ficha_paciente(db, paciente_id)
    historia["generado_en"] = reloj.ahora()
    alias = historia["paciente"]["identificador"]
    return construir_pdf(historia), f"historia-clinica-{alias}.pdf"
