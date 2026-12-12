"""Módulo nucleo — capa 2, el único que cambia el estado del hospital.

Graba el evento y mueve el gemelo si la transición existe en la configuración de la institución.

Publica: Evento, GemeloEstado, Episodio, ProgramacionCirugia, aplicar(), reglas (catálogo de acciones y transiciones).
Consume: institucion (estados, transiciones, recursos).
"""

from medihelp.nucleo.modelos import Episodio, Evento, GemeloEstado, Paciente, ProgramacionCirugia

__all__ = ["Episodio", "Evento", "GemeloEstado", "Paciente", "ProgramacionCirugia"]
