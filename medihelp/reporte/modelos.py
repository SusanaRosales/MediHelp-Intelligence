from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from medihelp.db import Base


class Tramo(Base):
    __tablename__ = "tramos"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    hospital_id: Mapped[str] = mapped_column(ForeignKey("hospitales.id"))
    episodio_id: Mapped[str] = mapped_column(ForeignKey("episodios.id"))
    orden: Mapped[int] = mapped_column(Integer)
    ocurrido_en: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    clase: Mapped[str] = mapped_column(String(32))
    autor_nombre: Mapped[str] = mapped_column(String(200))
    accion: Mapped[str] = mapped_column(String(64))
    recurso_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    recurso_codigo: Mapped[str | None] = mapped_column(String(64), nullable=True)
    estado_anterior: Mapped[str | None] = mapped_column(String(64), nullable=True)
    estado_nuevo: Mapped[str | None] = mapped_column(String(64), nullable=True)
    fuente: Mapped[str] = mapped_column(String(32))
    resultado: Mapped[str] = mapped_column(String(32))
    texto: Mapped[str] = mapped_column(String(800))
    carga: Mapped[dict] = mapped_column(JSON, default=dict)
    evento_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    recomendacion_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    prediccion_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
