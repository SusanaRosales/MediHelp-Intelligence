from __future__ import annotations

from datetime import datetime, timedelta

from medihelp.tiempo import ZONA, asegurar


class Reloj:
    def ahora(self) -> datetime:
        raise NotImplementedError


class RelojSistema(Reloj):
    def ahora(self) -> datetime:
        return datetime.now(ZONA)


class RelojVirtual(Reloj):
    """Reloj de la institución de demostración. La jornada lo adelanta."""

    def __init__(self, inicio: datetime):
        self._ahora = asegurar(inicio)

    def ahora(self) -> datetime:
        return self._ahora

    def fijar(self, momento: datetime) -> None:
        self._ahora = asegurar(momento)

    def avanzar(self, **delta) -> None:
        self._ahora = self._ahora + timedelta(**delta)
