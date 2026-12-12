from __future__ import annotations

from medihelp.contratos import Ocupacion
from medihelp.institucion.modelos import EstadoOperativo, Hospital, Recurso
from medihelp.nucleo.modelos import GemeloEstado


def _entero(porcentaje: float) -> int:
    return int(round(porcentaje * 100))


def calcular(hospital: Hospital, dotadas: int, por_estado: dict[str, int], sale_denominador: int) -> Ocupacion:
    ocupadas = por_estado.get("ocupada", 0)
    denominador = max(dotadas - sale_denominador, 0)
    porcentaje = (ocupadas / denominador) if denominador else 0.0
    return Ocupacion(
        ocupadas=ocupadas,
        dotadas=dotadas,
        bloqueadas=por_estado.get("bloqueada", 0),
        mantenimiento=por_estado.get("en_mantenimiento", 0),
        denominador=denominador,
        disponibles=por_estado.get("disponible", 0),
        reservadas=por_estado.get("reservada", 0),
        limpieza=por_estado.get("pendiente_limpieza", 0)
        + por_estado.get("en_limpieza", 0)
        + por_estado.get("pendiente_inspeccion", 0),
        porcentaje=porcentaje,
        porcentaje_entero=_entero(porcentaje),
        centro_camas=int(round(denominador * hospital.meta_ocupacion)),
        banda_baja_camas=int(round(denominador * hospital.banda_baja)),
        banda_alta_camas=int(round(denominador * hospital.banda_alta)),
        dentro_de_banda=hospital.banda_baja <= porcentaje <= hospital.banda_alta,
        sobre_aviso=porcentaje >= hospital.aviso_saturacion,
        holgura=porcentaje < hospital.banda_baja,
    )


def camas_contables(db, hospital_id: str):
    filas = (
        db.query(Recurso, GemeloEstado)
        .join(GemeloEstado, GemeloEstado.recurso_id == Recurso.id)
        .filter(Recurso.hospital_id == hospital_id, Recurso.tipo == "cama", Recurso.activa.is_(True))
        .all()
    )
    return [
        (recurso, gemelo)
        for recurso, gemelo in filas
        if not (recurso.es_contingencia and not recurso.contingencia_abierta)
    ]


def ocupacion_hospital(db, hospital_id: str) -> Ocupacion:
    hospital = db.get(Hospital, hospital_id)
    flags = {
        fila.codigo: fila
        for fila in db.query(EstadoOperativo).filter_by(hospital_id=hospital_id, tipo_recurso="cama")
    }
    por_estado: dict[str, int] = {}
    sale = 0
    camas = camas_contables(db, hospital_id)
    for _recurso, gemelo in camas:
        por_estado[gemelo.estado] = por_estado.get(gemelo.estado, 0) + 1
        meta = flags.get(gemelo.estado)
        if meta and meta.sale_denominador:
            sale += 1
    return calcular(hospital, len(camas), por_estado, sale)
