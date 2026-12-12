"""Módulo reporte — capa 4, lector del evento.

El reporte vivo del episodio: cada hecho, anotación o decisión suma un tramo sin reescribir los anteriores.

Publica: Tramo, agregar(), leer(), serializar().
Consume: solo la persistencia transversal.
"""

from medihelp.reporte.modelos import Tramo

__all__ = ["Tramo"]
