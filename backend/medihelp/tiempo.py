from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

ZONA = ZoneInfo("America/Bogota")
DIA_JORNADA = datetime(2026, 11, 18, tzinfo=ZONA)


def instante(hora: int, minuto: int = 0, dia: int = 0) -> datetime:
    base = DIA_JORNADA.replace(hour=hora, minute=minuto, second=0, microsecond=0)
    return base + timedelta(days=dia)


def asegurar(momento: datetime) -> datetime:
    if momento.tzinfo is None:
        return momento.replace(tzinfo=ZONA)
    return momento.astimezone(ZONA)


def turno_de(momento: datetime) -> str:
    hora = asegurar(momento).hour
    if 6 <= hora < 14:
        return "manana"
    if 14 <= hora < 22:
        return "tarde"
    return "noche"


def turno_legible(codigo: str) -> str:
    return {"manana": "mañana", "tarde": "tarde", "noche": "noche"}.get(codigo, codigo)


def horas_entre(inicio: datetime, fin: datetime) -> float:
    return (asegurar(fin) - asegurar(inicio)).total_seconds() / 3600
