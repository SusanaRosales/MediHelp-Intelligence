"""Módulo inteligencia — capa 6.

Estima estancia y ocupación y propone recomendaciones. No escribe gemelos: una aprobación entra como una
solicitud normal por ciclo.ejecutar, con autora humana.

Publica: Prediccion, Recomendacion, ModeloVersion, recalcular(), decidir(), simular_escenario().
Consume: nucleo (eventos y gemelos, en lectura), institucion, identidad, reporte y ciclo.
"""

from medihelp.inteligencia.modelos import ModeloVersion, Prediccion, Recomendacion

__all__ = ["ModeloVersion", "Prediccion", "Recomendacion"]
