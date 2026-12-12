from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, DateTime, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from medihelp.db import Base


class Prediccion(Base):
    __tablename__ = "predicciones"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    hospital_id: Mapped[str] = mapped_column(ForeignKey("hospitales.id"))
    episodio_id: Mapped[str | None] = mapped_column(ForeignKey("episodios.id"), nullable=True)
    area_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    tipo: Mapped[str] = mapped_column(String(64))
    valor: Mapped[dict] = mapped_column(JSON, default=dict)
    confianza: Mapped[float] = mapped_column(Float, default=0.5)
    modelo_nombre: Mapped[str] = mapped_column(String(80))
    modelo_version: Mapped[str] = mapped_column(String(80))
    calculado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    realidad: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class Recomendacion(Base):
    __tablename__ = "recomendaciones"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    hospital_id: Mapped[str] = mapped_column(ForeignKey("hospitales.id"))
    episodio_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    tipo: Mapped[str] = mapped_column(String(64))
    accion_codigo: Mapped[str] = mapped_column(String(64))
    accion_propuesta: Mapped[str] = mapped_column(String(400))
    parametros: Mapped[dict] = mapped_column(JSON, default=dict)
    motivo: Mapped[str] = mapped_column(String(800))
    recursos: Mapped[list] = mapped_column(JSON, default=list)
    beneficio: Mapped[str] = mapped_column(String(400), default="")
    riesgos: Mapped[str] = mapped_column(String(400), default="")
    confianza: Mapped[float] = mapped_column(Float, default=0.5)
    impacto: Mapped[str] = mapped_column(String(400), default="")
    estado: Mapped[str] = mapped_column(String(32), default="pendiente")
    calculado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    decidida_por_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    decidida_por_nombre: Mapped[str | None] = mapped_column(String(200), nullable=True)
    decidida_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ModeloVersion(Base):
    __tablename__ = "modelos_version"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    hospital_id: Mapped[str] = mapped_column(ForeignKey("hospitales.id"))
    nombre: Mapped[str] = mapped_column(String(80))
    version: Mapped[str] = mapped_column(String(80))
    estado: Mapped[str] = mapped_column(String(32), default="espera")
    aprobada_por: Mapped[str | None] = mapped_column(String(200), nullable=True)
    aprobada_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notas: Mapped[str] = mapped_column(String(400), default="")
