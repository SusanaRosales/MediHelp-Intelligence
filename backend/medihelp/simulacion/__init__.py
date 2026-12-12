"""Módulo simulacion — capa 8.

Hace correr una jornada sintética por la misma entrada que usaría el hospital real, en la institución de
demostración.

Publica: correr_jornada() y correr_recorridos().
Consume: conexion, ciclo, inteligencia, nucleo y recorrido.
"""

from medihelp.simulacion.jornada import correr_jornada, correr_recorridos

__all__ = ["correr_jornada", "correr_recorridos"]
