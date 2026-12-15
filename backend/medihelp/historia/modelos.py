from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from medihelp.db import Base


class Tratamiento(Base):
    __tablename__ = "tratamientos"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    hospital_id: Mapped[str] = mapped_column(ForeignKey("hospitales.id"))
    paciente_id: Mapped[str] = mapped_column(ForeignKey("pacientes.id"))
    episodio_id: Mapped[str] = mapped_column(ForeignKey("episodios.id"))
    nombre: Mapped[str] = mapped_column(String(200))
    detalle: Mapped[str] = mapped_column(String(800), default="")
    autor_id: Mapped[str] = mapped_column(String(64))
    autor_nombre: Mapped[str] = mapped_column(String(200))
    ocurrido_en: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    evento_id: Mapped[str | None] = mapped_column(String(64), nullable=True)


class Procedimiento(Base):
    __tablename__ = "procedimientos"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    hospital_id: Mapped[str] = mapped_column(ForeignKey("hospitales.id"))
    paciente_id: Mapped[str] = mapped_column(ForeignKey("pacientes.id"))
    episodio_id: Mapped[str] = mapped_column(ForeignKey("episodios.id"))
    nombre: Mapped[str] = mapped_column(String(200))
    detalle: Mapped[str] = mapped_column(String(800), default="")
    autor_id: Mapped[str] = mapped_column(String(64))
    autor_nombre: Mapped[str] = mapped_column(String(200))
    ocurrido_en: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    evento_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
