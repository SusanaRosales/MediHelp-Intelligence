"""Módulo estacion — capa 7, superficie del punto de atención.

Identifica a la persona en la estación y arma su lista numerada de acciones. La imagen de la cámara no
llega aquí: solo la señal.

Publica: identificar() y resolver_gesto() (SesionEstacion, AccionNumerada).
Consume: institucion (personas, responsabilidades, estaciones), nucleo (programaciones y gemelos), credenciales.
"""

from medihelp.estacion.servicio import identificar, resolver_gesto

__all__ = ["identificar", "resolver_gesto"]
