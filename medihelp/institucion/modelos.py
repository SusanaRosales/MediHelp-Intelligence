from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from medihelp.db import Base


class Hospital(Base):
    __tablename__ = "hospitales"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    nombre: Mapped[str] = mapped_column(String(200))
    es_simulacion: Mapped[bool] = mapped_column(Boolean, default=False)
    meta_ocupacion: Mapped[float] = mapped_column(Float, default=0.85)
    banda_baja: Mapped[float] = mapped_column(Float, default=0.82)
    banda_alta: Mapped[float] = mapped_column(Float, default=0.88)
    aviso_saturacion: Mapped[float] = mapped_column(Float, default=0.90)
    piso_holgura: Mapped[float] = mapped_column(Float, default=0.75)
    minutos_limpieza_cama: Mapped[int] = mapped_column(Integer, default=40)
    minutos_limpieza_quirofano: Mapped[int] = mapped_column(Integer, default=25)
    tasa_ingresos_por_hora: Mapped[float] = mapped_column(Float, default=2.0)
    zona_horaria: Mapped[str] = mapped_column(String(64), default="America/Bogota")


class Area(Base):
    __tablename__ = "areas"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    hospital_id: Mapped[str] = mapped_column(ForeignKey("hospitales.id"))
    codigo: Mapped[str] = mapped_column(String(64))
    nombre: Mapped[str] = mapped_column(String(200))
    piso: Mapped[int] = mapped_column(Integer, default=1)
    exige_inspeccion: Mapped[bool] = mapped_column(Boolean, default=False)
    tope_carga_enfermeria: Mapped[int] = mapped_column(Integer, default=6)
    enfermeras_en_turno: Mapped[int] = mapped_column(Integer, default=4)
    tipo_cama: Mapped[str] = mapped_column(String(64), default="general")


class Habitacion(Base):
    __tablename__ = "habitaciones"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    hospital_id: Mapped[str] = mapped_column(ForeignKey("hospitales.id"))
    area_id: Mapped[str] = mapped_column(ForeignKey("areas.id"))
    codigo: Mapped[str] = mapped_column(String(64))
    piso: Mapped[int] = mapped_column(Integer)


class Recurso(Base):
    __tablename__ = "recursos"
    __table_args__ = (UniqueConstraint("hospital_id", "codigo", name="uq_recurso_codigo"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    hospital_id: Mapped[str] = mapped_column(ForeignKey("hospitales.id"))
    tipo: Mapped[str] = mapped_column(String(32))
    codigo: Mapped[str] = mapped_column(String(64))
    nombre: Mapped[str] = mapped_column(String(200))
    area_id: Mapped[str | None] = mapped_column(ForeignKey("areas.id"), nullable=True)
    habitacion_id: Mapped[str | None] = mapped_column(ForeignKey("habitaciones.id"), nullable=True)
    tipo_cama: Mapped[str | None] = mapped_column(String(64), nullable=True)
    es_contingencia: Mapped[bool] = mapped_column(Boolean, default=False)
    contingencia_abierta: Mapped[bool] = mapped_column(Boolean, default=False)
    activa: Mapped[bool] = mapped_column(Boolean, default=True)
    persona_id: Mapped[str | None] = mapped_column(String(64), nullable=True)


class Persona(Base):
    __tablename__ = "personas"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    hospital_id: Mapped[str] = mapped_column(ForeignKey("hospitales.id"))
    nombre: Mapped[str] = mapped_column(String(200))
    cargo: Mapped[str] = mapped_column(String(120))
    especialidad: Mapped[str] = mapped_column(String(120), default="")
    area_id: Mapped[str | None] = mapped_column(ForeignKey("areas.id"), nullable=True)
    turno: Mapped[str] = mapped_column(String(32), default="manana")
    identificacion: Mapped[str] = mapped_column(String(64))
    activa: Mapped[bool] = mapped_column(Boolean, default=True)
    es_sistema: Mapped[bool] = mapped_column(Boolean, default=False)
    consentimiento_rostro: Mapped[bool] = mapped_column(Boolean, default=False)


class Credencial(Base):
    __tablename__ = "credenciales"
    __table_args__ = (UniqueConstraint("persona_id", "tipo", name="uq_credencial"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    persona_id: Mapped[str] = mapped_column(ForeignKey("personas.id"))
    tipo: Mapped[str] = mapped_column(String(32))
    huella: Mapped[str] = mapped_column(String(128))


class Responsabilidad(Base):
    __tablename__ = "responsabilidades"
    __table_args__ = (UniqueConstraint("hospital_id", "accion", name="uq_responsabilidad_accion"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    hospital_id: Mapped[str] = mapped_column(ForeignKey("hospitales.id"))
    codigo: Mapped[str] = mapped_column(String(64))
    descripcion: Mapped[str] = mapped_column(String(300))
    accion: Mapped[str] = mapped_column(String(64))
    critica: Mapped[bool] = mapped_column(Boolean, default=False)
    exige_rfid: Mapped[bool] = mapped_column(Boolean, default=False)
    rostro_si_camara: Mapped[bool] = mapped_column(Boolean, default=False)
    activa: Mapped[bool] = mapped_column(Boolean, default=True)


class AsignacionResponsabilidad(Base):
    __tablename__ = "asignaciones"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    hospital_id: Mapped[str] = mapped_column(ForeignKey("hospitales.id"))
    persona_id: Mapped[str] = mapped_column(ForeignKey("personas.id"))
    responsabilidad_id: Mapped[str] = mapped_column(ForeignKey("responsabilidades.id"))
    area_id: Mapped[str | None] = mapped_column(ForeignKey("areas.id"), nullable=True)
    turno: Mapped[str | None] = mapped_column(String(32), nullable=True)
    tipo_recurso: Mapped[str | None] = mapped_column(String(32), nullable=True)
    vigencia_inicio: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    vigencia_fin: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    activa: Mapped[bool] = mapped_column(Boolean, default=True)


class Delegacion(Base):
    __tablename__ = "delegaciones"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    hospital_id: Mapped[str] = mapped_column(ForeignKey("hospitales.id"))
    delegante_id: Mapped[str] = mapped_column(ForeignKey("personas.id"))
    delegado_id: Mapped[str] = mapped_column(ForeignKey("personas.id"))
    responsabilidad_id: Mapped[str] = mapped_column(ForeignKey("responsabilidades.id"))
    area_id: Mapped[str | None] = mapped_column(ForeignKey("areas.id"), nullable=True)
    tipo_recurso: Mapped[str | None] = mapped_column(String(32), nullable=True)
    inicio: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    vencimiento: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    motivo: Mapped[str] = mapped_column(String(400), default="")
    estado: Mapped[str] = mapped_column(String(32), default="vigente")


class EstacionDispositivo(Base):
    __tablename__ = "estaciones"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    hospital_id: Mapped[str] = mapped_column(ForeignKey("hospitales.id"))
    codigo: Mapped[str] = mapped_column(String(64))
    nombre: Mapped[str] = mapped_column(String(200))
    area_id: Mapped[str | None] = mapped_column(ForeignKey("areas.id"), nullable=True)
    tiene_rfid: Mapped[bool] = mapped_column(Boolean, default=True)
    tiene_camara: Mapped[bool] = mapped_column(Boolean, default=False)
    reconocimiento_facial: Mapped[bool] = mapped_column(Boolean, default=False)


class Conector(Base):
    __tablename__ = "conectores"
    __table_args__ = (UniqueConstraint("hospital_id", "tipo", name="uq_conector"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    hospital_id: Mapped[str] = mapped_column(ForeignKey("hospitales.id"))
    tipo: Mapped[str] = mapped_column(String(32))
    estado: Mapped[str] = mapped_column(String(32), default="detenido")
    ultimo_hecho_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ultimo_error: Mapped[str | None] = mapped_column(String(400), nullable=True)
    detalle: Mapped[dict] = mapped_column(JSON, default=dict)


class BitacoraConfig(Base):
    __tablename__ = "bitacora_config"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    hospital_id: Mapped[str] = mapped_column(ForeignKey("hospitales.id"))
    autor_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    autor_nombre: Mapped[str] = mapped_column(String(200))
    ocurrido_en: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    entidad: Mapped[str] = mapped_column(String(64))
    entidad_id: Mapped[str] = mapped_column(String(64))
    anterior: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    nuevo: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class EstadoOperativo(Base):
    __tablename__ = "estados_operativos"
    __table_args__ = (UniqueConstraint("hospital_id", "tipo_recurso", "codigo", name="uq_estado"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    hospital_id: Mapped[str] = mapped_column(ForeignKey("hospitales.id"))
    tipo_recurso: Mapped[str] = mapped_column(String(32))
    codigo: Mapped[str] = mapped_column(String(64))
    nombre: Mapped[str] = mapped_column(String(120))
    cuenta_ocupada: Mapped[bool] = mapped_column(Boolean, default=False)
    sale_denominador: Mapped[bool] = mapped_column(Boolean, default=False)
    es_ofertable: Mapped[bool] = mapped_column(Boolean, default=False)


class TransicionEstado(Base):
    __tablename__ = "transiciones"
    __table_args__ = (
        UniqueConstraint("hospital_id", "tipo_recurso", "accion", "origen", "destino", name="uq_transicion"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    hospital_id: Mapped[str] = mapped_column(ForeignKey("hospitales.id"))
    tipo_recurso: Mapped[str] = mapped_column(String(32))
    accion: Mapped[str] = mapped_column(String(64))
    origen: Mapped[str] = mapped_column(String(64))
    destino: Mapped[str] = mapped_column(String(64))
