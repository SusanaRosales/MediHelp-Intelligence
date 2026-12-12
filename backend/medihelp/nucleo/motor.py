from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.orm import Session

from medihelp.ids import nuevo_id
from medihelp.institucion.modelos import Recurso, TransicionEstado
from medihelp.nucleo.modelos import Evento, GemeloEstado
from medihelp.reloj import Reloj


@dataclass
class Efecto:
    resultado: str
    evento_id: str | None = None
    motivo: str | None = None
    recurso_id: str | None = None
    estado_anterior: str | None = None
    estado_nuevo: str | None = None
    episodio_id: str | None = None
    texto: str = ""
    clase: str = "hecho"
    nota: str = ""
    aviso: str | None = None


def foto_de(gemelo: GemeloEstado) -> dict:
    def iso(valor: datetime | None) -> str | None:
        return valor.isoformat() if valor else None

    return {
        "estado": gemelo.estado,
        "episodio_id": gemelo.episodio_id,
        "alias_paciente": gemelo.alias_paciente,
        "responsable_id": gemelo.responsable_id,
        "ocupada_desde": iso(gemelo.ocupada_desde),
        "disponible_estimada": iso(gemelo.disponible_estimada),
        "detalle": dict(gemelo.detalle or {}),
    }


def _aplicar_foto(gemelo: GemeloEstado, foto: dict, cuando: datetime) -> None:
    gemelo.estado = foto.get("estado") or gemelo.estado
    gemelo.episodio_id = foto.get("episodio_id")
    gemelo.alias_paciente = foto.get("alias_paciente")
    gemelo.responsable_id = foto.get("responsable_id")
    ocupada = foto.get("ocupada_desde")
    estimada = foto.get("disponible_estimada")
    gemelo.ocupada_desde = datetime.fromisoformat(ocupada) if ocupada else None
    gemelo.disponible_estimada = datetime.fromisoformat(estimada) if estimada else None
    gemelo.detalle = dict(foto.get("detalle") or {})
    gemelo.actualizado_en = cuando


def transicion_permitida(db: Session, hospital_id: str, tipo: str, accion: str, origen: str, destino: str) -> bool:
    fila = (
        db.query(TransicionEstado)
        .filter_by(hospital_id=hospital_id, tipo_recurso=tipo, accion=accion, origen=origen, destino=destino)
        .one_or_none()
    )
    return fila is not None


def obstaculo(
    db: Session,
    hospital_id: str,
    tipo: str,
    accion: str,
    origen: str,
    destino: str,
    version_actual: int,
    version_esperada: int | None,
) -> str | None:
    if version_esperada is not None and version_actual != version_esperada:
        return "El recurso cambió mientras se confirmaba la acción."
    if not transicion_permitida(db, hospital_id, tipo, accion, origen, destino):
        return f"No está permitido pasar de {origen} a {destino}."
    return None


def cambiar_gemelo(
    db: Session,
    reloj: Reloj,
    *,
    solicitud_id: str,
    recurso: Recurso,
    estado_nuevo: str,
    autor_tipo: str,
    autor_id: str,
    autor_nombre: str,
    fuente: str,
    dispositivo_id: str | None,
    tipo: str,
    episodio_id: str | None,
    carga: dict | None = None,
    version_esperada: int | None = None,
    mutar: Callable[[GemeloEstado], None] | None = None,
) -> Evento:
    gemelo = db.get(GemeloEstado, recurso.id)
    if gemelo is None:
        raise RuntimeError(f"Sin gemelo para {recurso.codigo}")
    anterior = gemelo.estado
    traba = obstaculo(
        db, recurso.hospital_id, recurso.tipo, tipo, anterior, estado_nuevo, gemelo.version, version_esperada
    )
    if traba:
        raise RuntimeError(traba)
    if mutar:
        mutar(gemelo)
    gemelo.estado = estado_nuevo
    gemelo.version += 1
    gemelo.actualizado_en = reloj.ahora()
    evento = Evento(
        id=nuevo_id(),
        solicitud_id=solicitud_id,
        hospital_id=recurso.hospital_id,
        tipo=tipo,
        ocurrido_en=reloj.ahora(),
        autor_tipo=autor_tipo,
        autor_id=autor_id,
        autor_nombre=autor_nombre,
        recurso_id=recurso.id,
        episodio_id=episodio_id,
        estado_anterior=anterior,
        estado_nuevo=estado_nuevo,
        fuente=fuente,
        resultado="aplicado",
        dispositivo_id=dispositivo_id,
        carga={**(carga or {}), "foto": foto_de(gemelo)},
        version_gemelo=gemelo.version,
        motivo=None,
    )
    db.add(evento)
    db.flush()
    return evento


def rechazar(
    db: Session,
    reloj: Reloj,
    solicitud,
    persona,
    motivo: str,
    recurso: Recurso | None = None,
    episodio_id: str | None = None,
) -> Evento:
    anterior = None
    if recurso is not None:
        gemelo = db.get(GemeloEstado, recurso.id)
        anterior = gemelo.estado if gemelo else None
    evento = Evento(
        id=nuevo_id(),
        solicitud_id=solicitud.solicitud_id,
        hospital_id=solicitud.hospital_id,
        tipo=solicitud.accion,
        ocurrido_en=reloj.ahora(),
        autor_tipo="sistema" if persona.es_sistema else "persona",
        autor_id=persona.id,
        autor_nombre=persona.nombre,
        recurso_id=recurso.id if recurso else None,
        episodio_id=episodio_id,
        estado_anterior=anterior,
        estado_nuevo=None,
        fuente=solicitud.fuente,
        resultado="rechazado",
        dispositivo_id=solicitud.dispositivo_id,
        carga={"motivo": motivo},
        version_gemelo=None,
        motivo=motivo,
    )
    db.add(evento)
    db.flush()
    return evento


def efecto_rechazo(evento: Evento, motivo: str, episodio_id: str | None, recurso: Recurso | None = None) -> Efecto:
    return Efecto(
        resultado="rechazado",
        evento_id=evento.id,
        motivo=motivo,
        recurso_id=recurso.id if recurso else None,
        estado_anterior=evento.estado_anterior,
        episodio_id=episodio_id,
        texto=motivo,
        clase="hecho",
    )


def efecto_aplicado(evento: Evento, texto: str, clase: str = "hecho") -> Efecto:
    return Efecto(
        resultado="aplicado",
        evento_id=evento.id,
        recurso_id=evento.recurso_id,
        estado_anterior=evento.estado_anterior,
        estado_nuevo=evento.estado_nuevo,
        episodio_id=evento.episodio_id,
        texto=texto,
        clase=clase,
    )


def rehacer_foto(db: Session, hospital_id: str) -> int:
    recursos = db.query(Recurso).filter_by(hospital_id=hospital_id).all()
    eventos = (
        db.query(Evento)
        .filter(
            Evento.hospital_id == hospital_id,
            Evento.resultado == "aplicado",
            Evento.recurso_id.is_not(None),
            Evento.estado_nuevo.is_not(None),
        )
        .order_by(Evento.ocurrido_en, Evento.id)
        .all()
    )
    por_recurso: dict[str, list[Evento]] = {}
    for evento in eventos:
        por_recurso.setdefault(evento.recurso_id, []).append(evento)
    tocados = 0
    for recurso in recursos:
        gemelo = db.get(GemeloEstado, recurso.id)
        if gemelo is None:
            continue
        propios = por_recurso.get(recurso.id, [])
        if not propios:
            continue
        for evento in propios:
            foto = (evento.carga or {}).get("foto")
            if foto:
                _aplicar_foto(gemelo, foto, evento.ocurrido_en)
            else:
                gemelo.estado = evento.estado_nuevo
                gemelo.actualizado_en = evento.ocurrido_en
        gemelo.version = len(propios)
        tocados += 1
    db.flush()
    return tocados
