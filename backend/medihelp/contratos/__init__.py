"""Módulo contratos — capa 0, transversal.

Contratos con nombre entre las capas. Las capas no comparten tablas: comparten estos objetos.

Publica: SolicitudAccion, PermisoEfectivo, ResultadoAccion, HechoExterno, Alerta, ResumenTorre y demás.
Consume: nada del paquete; solo Pydantic.
"""

from medihelp.contratos.objetos import (
    AccionNumerada,
    Alerta,
    CamaPlano,
    HechoExterno,
    Ocupacion,
    PermisoEfectivo,
    RespuestaCupo,
    ResultadoAccion,
    ResumenTorre,
    SenalEstacion,
    SesionEstacion,
    SolicitudAccion,
)

__all__ = [
    "AccionNumerada",
    "Alerta",
    "CamaPlano",
    "HechoExterno",
    "Ocupacion",
    "PermisoEfectivo",
    "RespuestaCupo",
    "ResultadoAccion",
    "ResumenTorre",
    "SenalEstacion",
    "SesionEstacion",
    "SolicitudAccion",
]
