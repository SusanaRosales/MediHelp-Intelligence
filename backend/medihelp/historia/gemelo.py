from __future__ import annotations

from medihelp.institucion.modelos import Recurso
from medihelp.nucleo.modelos import Episodio, GemeloEstado, Paciente
from medihelp.nucleo.motor import foto_de
from medihelp.nucleo.modelos import Evento
from medihelp.ids import nuevo_id


def id_recurso_paciente(paciente_id: str) -> str:
    return f"rec-pac-{paciente_id}"[:64]


def asegurar_gemelo_paciente(db, reloj, paciente: Paciente, episodio: Episodio | None = None) -> Recurso:
    recurso_id = id_recurso_paciente(paciente.id)
    recurso = db.get(Recurso, recurso_id)
    if recurso is None:
        recurso = Recurso(
            id=recurso_id,
            hospital_id=paciente.hospital_id,
            tipo="paciente",
            codigo=paciente.identificador,
            nombre=paciente.alias,
            area_id=episodio.area_id if episodio is not None else None,
            habitacion_id=None,
            tipo_cama=None,
            es_contingencia=False,
            contingencia_abierta=False,
            activa=True,
            persona_id=None,
        )
        db.add(recurso)
        db.flush()
    else:
        recurso.codigo = paciente.identificador
        recurso.nombre = paciente.alias
        if episodio is not None and episodio.area_id:
            recurso.area_id = episodio.area_id

    gemelo = db.get(GemeloEstado, recurso.id)
    estado = episodio.estado if episodio is not None else "registrado"
    if gemelo is None:
        gemelo = GemeloEstado(
            recurso_id=recurso.id,
            hospital_id=paciente.hospital_id,
            estado=estado,
            version=1,
            episodio_id=episodio.id if episodio is not None else None,
            alias_paciente=paciente.alias,
            responsable_id=None,
            ocupada_desde=None,
            disponible_estimada=None,
            actualizado_en=reloj.ahora(),
            detalle={"paciente_id": paciente.id, "identificador": paciente.identificador},
        )
        db.add(gemelo)
        db.flush()
        db.add(
            Evento(
                id=nuevo_id(),
                solicitud_id=f"genesis-{recurso.id}",
                hospital_id=paciente.hospital_id,
                tipo="alta_recurso",
                ocurrido_en=reloj.ahora(),
                autor_tipo="sistema",
                autor_id="p-ruiz",
                autor_nombre="A. Ruiz",
                recurso_id=recurso.id,
                episodio_id=episodio.id if episodio is not None else None,
                estado_anterior=None,
                estado_nuevo=estado,
                fuente="adaptador",
                resultado="aplicado",
                dispositivo_id=None,
                carga={"foto": foto_de(gemelo), "paciente_id": paciente.id},
                version_gemelo=1,
                motivo=None,
            )
        )
    else:
        anterior = gemelo.estado
        gemelo.estado = estado
        gemelo.episodio_id = episodio.id if episodio is not None else gemelo.episodio_id
        gemelo.alias_paciente = paciente.alias
        gemelo.actualizado_en = reloj.ahora()
        detalle = dict(gemelo.detalle or {})
        detalle["paciente_id"] = paciente.id
        detalle["identificador"] = paciente.identificador
        if episodio is not None:
            detalle["cama_id"] = episodio.cama_id
            detalle["servicio"] = episodio.servicio
        gemelo.detalle = detalle
        gemelo.version += 1
        db.add(
            Evento(
                id=nuevo_id(),
                solicitud_id=f"sync-{recurso.id}-{gemelo.version}",
                hospital_id=paciente.hospital_id,
                tipo="sincronizar_gemelo_paciente",
                ocurrido_en=reloj.ahora(),
                autor_tipo="sistema",
                autor_id="p-ruiz",
                autor_nombre="A. Ruiz",
                recurso_id=recurso.id,
                episodio_id=episodio.id if episodio is not None else gemelo.episodio_id,
                estado_anterior=anterior,
                estado_nuevo=estado,
                fuente="adaptador",
                resultado="aplicado",
                dispositivo_id=None,
                carga={"foto": foto_de(gemelo), "paciente_id": paciente.id},
                version_gemelo=gemelo.version,
                motivo=None,
            )
        )
    db.flush()
    return recurso


def sincronizar_por_episodio(db, reloj, episodio_id: str | None) -> None:
    if not episodio_id:
        return
    episodio = db.get(Episodio, episodio_id)
    if episodio is None:
        return
    paciente = db.get(Paciente, episodio.paciente_id)
    if paciente is None:
        return
    asegurar_gemelo_paciente(db, reloj, paciente, episodio)
