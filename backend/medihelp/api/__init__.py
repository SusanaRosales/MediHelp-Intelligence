"""Módulo api — capa 9, composición.

Expone el motor por HTTP y monta los demás módulos en un solo proceso. No escribe estado por otro camino:
toda acción pasa por ciclo.ejecutar.

Publica: los endpoints /api/* (torre, estación, reporte, institución, inteligencia, conexión, simulación).
Consume: el servicio público de cada módulo.
"""
