"""Módulo conexion — capa 6, entradas.

Traduce lo que el hospital ya tiene (AS/400, DB2, BLE, RFID de puntos de control, HL7, Orbital, BMI) a un
HechoExterno y lo entrega al ciclo con un actor de sistema de permiso acotado.

Publica: incorporar(), los adaptadores y ConflictoFuente.
Consume: ciclo.ejecutar, institucion (conectores) y nucleo.reglas (acciones documentadas).
"""

from medihelp.conexion.modelos import ConflictoFuente

__all__ = ["ConflictoFuente"]
