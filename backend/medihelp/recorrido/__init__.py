"""Módulo recorrido — capa 4, lector del evento.

Mide los tiempos del paciente de portería a salida. Un hito nunca se escribe solo: nace de un Evento
aplicado del núcleo.

Publica: HitoCatalogo, HitoEpisodio, ParametroRecorrido, recorrido(), anotar_hito(), obstaculo_hito(), parametro().
Consume: nucleo (Evento, Episodio, reglas) e institucion (personas, responsabilidades).
"""

from medihelp.recorrido.modelos import HitoCatalogo, HitoEpisodio, ParametroRecorrido

__all__ = ["HitoCatalogo", "HitoEpisodio", "ParametroRecorrido"]
