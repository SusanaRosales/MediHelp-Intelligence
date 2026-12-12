from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from medihelp.db import Base


class Paciente(Base):
    __tablename__ = "pacientes"
    __table_args__ = (UniqueConstraint("hospital_id", "identificador", name="uq_paciente"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    hospital_id: Mapped[str] = mapped_column(ForeignKey("hospitales.id"))
    alias: Mapped[str] = mapped_column(String(200))
    identificador: Mapped[str] = mapped_column(String(64))


class Episodio(Base):
    __tablename__ = "episodios"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    hospital_id: Mapped[str] = mapped_column(ForeignKey("hospitales.id"))
    paciente_id: Mapped[str] = mapped_column(ForeignKey("pacientes.id"))
    alias_paciente: Mapped[str] = mapped_column(String(200))
    servicio: Mapped[str] = mapped_column(String(64))
    motivo_operativo: Mapped[str] = mapped_column(String(300), default="")
    tipo_cama: Mapped[str] = mapped_column(String(64), default="general")
    area_id: Mapped[str | None] = mapped_column(ForeignKey("areas.id"), nullable=True)
    estado: Mapped[str] = mapped_column(String(32), default="en_valoracion")
    avalada: Mapped[bool] = mapped_column(Boolean, default=False)
    reingreso: Mapped[bool] = mapped_column(Boolean, default=False)
    cama_id: Mapped[str | None] = mapped_column(ForeignKey("recursos.id"), nullable=True)
    quirofano_id: Mapped[str | None] = mapped_column(ForeignKey("recursos.id"), nullable=True)
    abierto_en: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    cerrado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    alta_indicada_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    prolonga: Mapped[bool] = mapped_column(Boolean, default=False)


class ProgramacionCirugia(Base):
    __tablename__ = "programaciones"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    hospital_id: Mapped[str] = mapped_column(ForeignKey("hospitales.id"))
    episodio_id: Mapped[str | None] = mapped_column(ForeignKey("episodios.id"), nullable=True)
    quirofano_id: Mapped[str] = mapped_column(ForeignKey("recursos.id"))
    cirujano_id: Mapped[str] = mapped_column(ForeignKey("personas.id"))
    anestesiologo_id: Mapped[str | None] = mapped_column(ForeignKey("personas.id"), nullable=True)
    inicio_previsto: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    fin_previsto: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    duracion_minutos: Mapped[int] = mapped_column(Integer, default=60)
    estado: Mapped[str] = mapped_column(String(32), default="programada")


class Evento(Base):
    __tablename__ = "eventos"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    solicitud_id: Mapped[str] = mapped_column(String(80), unique=True)
    hospital_id: Mapped[str] = mapped_column(ForeignKey("hospitales.id"))
    tipo: Mapped[str] = mapped_column(String(64))
    ocurrido_en: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    autor_tipo: Mapped[str] = mapped_column(String(32))
    autor_id: Mapped[str] = mapped_column(String(64))
    autor_nombre: Mapped[str] = mapped_column(String(200))
    recurso_id: Mapped[str | None] = mapped_column(ForeignKey("recursos.id"), nullable=True)
    episodio_id: Mapped[str | None] = mapped_column(ForeignKey("episodios.id"), nullable=True)
    estado_anterior: Mapped[str | None] = mapped_column(String(64), nullable=True)
    estado_nuevo: Mapped[str | None] = mapped_column(String(64), nullable=True)
    fuente: Mapped[str] = mapped_column(String(32))
    resultado: Mapped[str] = mapped_column(String(32))
    dispositivo_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    carga: Mapped[dict] = mapped_column(JSON, default=dict)
    version_gemelo: Mapped[int | None] = mapped_column(Integer, nullable=True)
    motivo: Mapped[str | None] = mapped_column(String(400), nullable=True)


class GemeloEstado(Base):
    __tablename__ = "gemelos"

    recurso_id: Mapped[str] = mapped_column(ForeignKey("recursos.id"), primary_key=True)
    hospital_id: Mapped[str] = mapped_column(ForeignKey("hospitales.id"))
    estado: Mapped[str] = mapped_column(String(64))
    version: Mapped[int] = mapped_column(Integer, default=1)
    episodio_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    alias_paciente: Mapped[str | None] = mapped_column(String(200), nullable=True)
    responsable_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    ocupada_desde: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    disponible_estimada: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    actualizado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    detalle: Mapped[dict] = mapped_column(JSON, default=dict)
