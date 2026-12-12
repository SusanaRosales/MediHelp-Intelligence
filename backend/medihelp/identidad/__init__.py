"""Módulo identidad — capa 3.

Responde una sola pregunta: ¿esta persona, en este dispositivo y en este instante, tiene vigente la
responsabilidad de esta acción sobre este recurso?

Publica: evaluar() -> PermisoEfectivo.
Consume: institucion (responsabilidades, asignaciones, delegaciones, credenciales) y nucleo (programación quirúrgica).
"""

from medihelp.identidad.servicio import evaluar

__all__ = ["evaluar"]
