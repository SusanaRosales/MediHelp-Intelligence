"""Módulo torre — capa 7, superficie de control.

Lee el estado ya publicado por el núcleo y arma el resumen del turno, el plano, las fichas y las alertas.
No recalcula ni escribe estado.

Publica: resumen() (con alertas), plano(), detalle(), listar_gemelos(), cupo().
Consume: nucleo, inteligencia, recorrido e institucion.
"""

from medihelp.torre.servicio import cupo, detalle, listar_gemelos, plano, resumen

__all__ = ["cupo", "detalle", "listar_gemelos", "plano", "resumen"]
