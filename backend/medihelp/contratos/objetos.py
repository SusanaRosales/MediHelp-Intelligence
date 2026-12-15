from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class SolicitudAccion(BaseModel):
    solicitud_id: str
    hospital_id: str
    persona_id: str
    accion: str
    dispositivo_id: str | None = None
    fuente: Literal["torre", "estacion", "adaptador"] = "torre"
    recurso_id: str | None = None
    episodio_id: str | None = None
    version_esperada: int | None = None
    confirmada: bool = False
    confirmacion_rfid: str | None = None
    senal_rostro: str | None = None
    datos: dict[str, Any] = Field(default_factory=dict)


class PermisoEfectivo(BaseModel):
    permitido: bool
    responsabilidad: str | None = None
    delegacion_id: str | None = None
    motivo: str | None = None
    vigencia: datetime | None = None


class ResultadoAccion(BaseModel):
    solicitud_id: str
    resultado: Literal["aplicado", "rechazado", "repetido"]
    evento_id: str | None = None
    motivo: str | None = None
    recurso_id: str | None = None
    estado_anterior: str | None = None
    estado_nuevo: str | None = None
    episodio_id: str | None = None
    aviso_ubicacion: str | None = None
    repetida: bool = False


class HechoExterno(BaseModel):
    clave_idempotencia: str
    hospital_id: str
    origen: str
    hora_origen: datetime
    tipo: str
    identificadores: dict[str, Any] = Field(default_factory=dict)
    carga: dict[str, Any] = Field(default_factory=dict)


class SenalEstacion(BaseModel):
    hospital_id: str
    dispositivo_id: str
    tipo: Literal["rfid", "qr", "clave", "rostro"]
    valor: str


class AccionNumerada(BaseModel):
    numero: int
    accion: str
    titulo: str
    recurso_id: str | None = None
    episodio_id: str | None = None
    critica: bool = False
    exige_rfid: bool = False
    exige_rostro: bool = False
    pide_datos: bool = False
    datos: dict[str, str] = Field(default_factory=dict)


class SesionEstacion(BaseModel):
    persona_id: str
    nombre: str
    cargo: str
    area: str | None = None
    dispositivo_id: str
    dispositivo_nombre: str
    pase: str
    pase_expira: datetime
    acciones: list[AccionNumerada]
    acciones_fuera_de_lista: int = 0
    aviso_ubicacion: str | None = None
    puede_administrar: bool = False


class Ocupacion(BaseModel):
    ocupadas: int
    dotadas: int
    bloqueadas: int
    mantenimiento: int
    denominador: int
    disponibles: int
    reservadas: int
    limpieza: int
    porcentaje: float
    porcentaje_entero: int
    centro_camas: int
    banda_baja_camas: int
    banda_alta_camas: int
    dentro_de_banda: bool
    sobre_aviso: bool
    holgura: bool


class Alerta(BaseModel):
    codigo: str
    texto: str
    hora: datetime | None = None
    recurso_id: str | None = None
    severidad: Literal["espera", "aviso"] = "espera"


class CamaPlano(BaseModel):
    recurso_id: str
    codigo: str
    habitacion: str | None
    area: str
    area_codigo: str
    piso: int
    tipo_cama: str | None
    estado: str
    estado_nombre: str
    es_contingencia: bool
    prioridad: int = 0
    disponible_estimada: datetime | None = None


class ResumenTorre(BaseModel):
    hospital_id: str
    hospital: str
    es_simulacion: bool
    ahora: datetime
    turno: str
    turno_legible: str
    ocupacion: Ocupacion
    meta: float
    banda_baja: float
    banda_alta: float
    aviso: float
    areas: list[dict[str, Any]]
    quirofanos: dict[str, int]
    personal: dict[str, int]
    equipos_disponibles: int
    alertas: list[Alerta]
    cambios: list[dict[str, Any]]
    recomendaciones_pendientes: int
    conectores: list[dict[str, Any]]
    pronostico: dict[str, Any] | None = None


class RespuestaCupo(BaseModel):
    tipo_cama: str
    puede_recibir: bool
    ocupacion: Ocupacion
    camas_disponibles_tipo: int
    proxima_liberacion: datetime | None
    texto: str
