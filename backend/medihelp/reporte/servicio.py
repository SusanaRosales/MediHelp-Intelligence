from __future__ import annotations

from sqlalchemy import func

from medihelp.ids import nuevo_id
from medihelp.reporte.modelos import Tramo


def agregar(
    db,
    reloj,
    *,
    hospital_id: str,
    episodio_id: str | None,
    clase: str,
    autor: str,
    accion: str,
    texto: str,
    fuente: str,
    resultado: str,
    recurso_id: str | None = None,
    recurso_codigo: str | None = None,
    estado_anterior: str | None = None,
    estado_nuevo: str | None = None,
    evento_id: str | None = None,
    recomendacion_id: str | None = None,
    prediccion_id: str | None = None,
    carga: dict | None = None,
) -> Tramo | None:
    if not episodio_id or not texto:
        return None
    orden = db.query(func.max(Tramo.orden)).filter(Tramo.episodio_id == episodio_id).scalar() or 0
    tramo = Tramo(
        id=nuevo_id(),
        hospital_id=hospital_id,
        episodio_id=episodio_id,
        orden=orden + 1,
        ocurrido_en=reloj.ahora(),
        clase=clase,
        autor_nombre=autor,
        accion=accion,
        recurso_id=recurso_id,
        recurso_codigo=recurso_codigo,
        estado_anterior=estado_anterior,
        estado_nuevo=estado_nuevo,
        fuente=fuente,
        resultado=resultado,
        texto=texto,
        carga=carga or {},
        evento_id=evento_id,
        recomendacion_id=recomendacion_id,
        prediccion_id=prediccion_id,
    )
    db.add(tramo)
    db.flush()
    return tramo


def leer(db, episodio_id: str) -> list[Tramo]:
    return (
        db.query(Tramo)
        .filter_by(episodio_id=episodio_id)
        .order_by(Tramo.orden)
        .all()
    )


def serializar(tramo: Tramo) -> dict:
    return {
        "id": tramo.id,
        "orden": tramo.orden,
        "ocurrido_en": tramo.ocurrido_en,
        "clase": tramo.clase,
        "autor": tramo.autor_nombre,
        "accion": tramo.accion,
        "recurso_id": tramo.recurso_id,
        "recurso_codigo": tramo.recurso_codigo,
        "estado_anterior": tramo.estado_anterior,
        "estado_nuevo": tramo.estado_nuevo,
        "fuente": tramo.fuente,
        "resultado": tramo.resultado,
        "texto": tramo.texto,
        "recomendacion_id": tramo.recomendacion_id,
        "prediccion_id": tramo.prediccion_id,
    }
