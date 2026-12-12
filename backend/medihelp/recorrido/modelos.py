from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from medihelp.db import Base


class HitoCatalogo(Base):
    """Hito del recorrido del paciente, configurable por institución."""

    __tablename__ = "hitos_catalogo"
    __table_args__ = (UniqueConstraint("hospital_id", "codigo", name="uq_hito_catalogo"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    hospital_id: Mapped[str] = mapped_column(ForeignKey("hospitales.id"))
    codigo: Mapped[str] = mapped_column(String(64))
    nombre: Mapped[str] = mapped_column(String(200))
    orden: Mapped[int] = mapped_column(Integer)
    acciones: Mapped[list] = mapped_column(JSON, default=list)
    activo: Mapped[bool] = mapped_column(Boolean, default=True)


class HitoEpisodio(Base):
    """Un hito ocurrido en un episodio. Siempre apunta al Evento del núcleo que lo produjo."""

    __tablename__ = "hitos_episodio"
    __table_args__ = (UniqueConstraint("episodio_id", "hito_codigo", name="uq_hito_episodio"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    hospital_id: Mapped[str] = mapped_column(ForeignKey("hospitales.id"))
    episodio_id: Mapped[str] = mapped_column(ForeignKey("episodios.id"))
    hito_codigo: Mapped[str] = mapped_column(String(64))
    ocurrido_en: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    registrado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    fuente: Mapped[str] = mapped_column(String(32))
    canal: Mapped[str] = mapped_column(String(32))
    confianza: Mapped[float] = mapped_column(Float, default=1.0)
    automatico: Mapped[bool] = mapped_column(Boolean, default=False)
    evento_id: Mapped[str] = mapped_column(ForeignKey("eventos.id"))
    autor_nombre: Mapped[str] = mapped_column(String(200))
    carga: Mapped[dict] = mapped_column(JSON, default=dict)


class ParametroRecorrido(Base):
    __tablename__ = "parametros_recorrido"
    __table_args__ = (UniqueConstraint("hospital_id", "codigo", name="uq_parametro_recorrido"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    hospital_id: Mapped[str] = mapped_column(ForeignKey("hospitales.id"))
    codigo: Mapped[str] = mapped_column(String(64))
    descripcion: Mapped[str] = mapped_column(String(300))
    minutos: Mapped[int] = mapped_column(Integer)
