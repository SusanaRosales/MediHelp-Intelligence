"""Módulo institucion — capa 1 (configuración) y capa 5 (administración).

modelos.py es la configuración vigente del hospital: recursos, personas, responsabilidades, estados y
transiciones. servicio.py y semilla.py la administran: alta y baja de personas, delegaciones, criticidad y
RFID por acción, umbrales del recorrido.

Publica: los modelos de configuración; crear_persona(), delegar(), configurar_accion(), configurar_parametro(), panorama().
Consume: identidad (permiso de administrar), nucleo (gemelo del personal), recorrido (parámetros).
"""

from medihelp.institucion.modelos import (
    Area,
    AsignacionResponsabilidad,
    BitacoraConfig,
    Conector,
    Credencial,
    Delegacion,
    EstadoOperativo,
    EstacionDispositivo,
    Habitacion,
    Hospital,
    Persona,
    Recurso,
    Responsabilidad,
    TransicionEstado,
)

__all__ = [
    "Area",
    "AsignacionResponsabilidad",
    "BitacoraConfig",
    "Conector",
    "Credencial",
    "Delegacion",
    "EstadoOperativo",
    "EstacionDispositivo",
    "Habitacion",
    "Hospital",
    "Persona",
    "Recurso",
    "Responsabilidad",
    "TransicionEstado",
]
