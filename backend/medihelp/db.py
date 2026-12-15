from __future__ import annotations

import os
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.pool import StaticPool


class Base(DeclarativeBase):
    pass


def url_por_defecto() -> str:
    raiz = Path(__file__).resolve().parent.parent
    carpeta = raiz / "data"
    carpeta.mkdir(exist_ok=True)
    return os.environ.get("DATABASE_URL", f"sqlite:///{(carpeta / 'medihelp.db').as_posix()}")


def crear_motor(url: str | None = None):
    destino = url or url_por_defecto()
    kwargs: dict = {"future": True}
    if destino.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
        if destino in {"sqlite://", "sqlite:///:memory:"}:
            kwargs["poolclass"] = StaticPool
    motor = create_engine(destino, **kwargs)
    if destino.startswith("sqlite"):

        @event.listens_for(motor, "connect")
        def _claves_foraneas(conn, _registro):
            cursor = conn.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return motor


def fabrica_de(motor):
    return sessionmaker(bind=motor, expire_on_commit=False, future=True)


def registrar_modelos() -> None:
    from medihelp.conexion import modelos as _conexion
    from medihelp.historia import modelos as _historia
    from medihelp.institucion import modelos as _institucion
    from medihelp.inteligencia import modelos as _inteligencia
    from medihelp.nucleo import modelos as _nucleo
    from medihelp.recorrido import modelos as _recorrido
    from medihelp.reporte import modelos as _reporte

    del _conexion, _historia, _institucion, _inteligencia, _nucleo, _recorrido, _reporte


def crear_tablas(motor) -> None:
    registrar_modelos()
    Base.metadata.create_all(motor)


def vaciar_tablas(db) -> None:
    registrar_modelos()
    for tabla in reversed(Base.metadata.sorted_tables):
        db.execute(tabla.delete())
