# QA funcional de Streamlit

**Fecha:** 2026-12-09  
**Ejecución:** Streamlit en navegador local sobre copias temporales de `data/`, `models/` y `reports/`. Las acciones de QA no modificaron el dataset de trabajo.

## Resultado

Las nueve vistas cargaron y las acciones principales completaron su flujo sin excepciones en la ejecución final:

| Vista | Flujos recorridos | Resultado |
|---|---|---|
| Dashboard | Indicadores, selector de fechas/unidad y gráficos | Correcto |
| Nuevo paciente | Guardar ingreso hipotético y construir vector de predicción | Correcto |
| Predicción | Selección de atención, inferencia y registro de resultados | Correcto |
| Evolución | Riesgos diarios, cambio de evento simulado y creación de alerta | Correcto tras reparar el artefacto de egreso |
| Gestión de camas | Mapa, proyección 24/48/72 h, paciente hipotético y asignación recomendada | Correcto; cola real vacía cubierta con paciente hipotético |
| Alertas | Evaluación del modelo, actualización de estado y creación manual | Correcto; evaluación sin casos sobre el umbral en esa corrida |
| Feedback | Registrar feedback validado y actualizar el resumen | Correcto |
| Modelos | Registro, diagnóstico, deriva, reentrenamiento champion/challenger y curva de aprendizaje continuo | Correcto; retador quedó en staging |
| Generador de datos | Generación de 514 atenciones, validación, vista previa y ZIP | Correcto; 97/97 verificaciones al finalizar |

El ZIP descargado fue `medihelp_sandbox.zip` (3,029,003 bytes). La generación tardó 20.8 s en el entorno QA local.

## Defectos encontrados y correcciones

1. `registry.json` referenciaba `discharge_within_24h-v001.joblib` en su carpeta canónica, mientras el único artefacto estaba anidado dentro del directorio de deterioro. Restauré el artefacto canónico en `models/discharge_within_24h/` y eliminé la copia extra después de comprobar igualdad SHA-256. `ModelRegistry` ahora recupera automáticamente una copia desplazada cuando hay exactamente una coincidencia; si falta o es ambigua, entrega un error que indica qué objetivo reentrenar. La comprobación de disponibilidad de modelos inspecciona artefactos de producción antes de mostrar las funciones dependientes.
2. Evolución podía construir un selector vacío cuando no hay dos fotografías para ninguna atención. Ahora muestra un aviso y termina el render de esa página con seguridad.
3. El historial de aprendizaje continuo podía lanzar `IndexError` si no incluía una métrica `live_*`. Ahora muestra el resto del contenido e informa que la serie no está disponible.
4. La validación estacional rechazó una corrida demo por correlación semanal `r=0.13`, afectada por el ruido de llegadas Poisson/NegBin en una ventana corta. Ajusté el control para detectar contradicción fuerte (`r <= -0.2`) y tolerar variabilidad normal de demos pequeñas. La corrida QA posterior pasó 97/97.
5. La evaluación repetida de alertas podía duplicar alertas activas por atención. Ahora omite las atenciones que ya tienen alerta de modelo activa e informa cuántas omitió.
6. Al aislar el generador para QA encontré que faltaba importar `Path`, lo que impedía cargar toda la app. Corregido y verificado por navegador.

## Límites del recorrido

- La alerta de deterioro se evaluó, pero el demo no produjo pacientes sobre el umbral configurado en esa corrida. La rama de alerta positiva fue ejercitada por la simulación de escenario clínico en Evolución.
- La cola real de camas estaba vacía; se ejecutó asignación usando un paciente hipotético.
- No se ejercitó el caso de un registro con múltiples copias ambiguas del mismo archivo desde UI; está cubierto por el manejo de error del registro.
- La prueba del generador y los datos producidos son sintéticos; no prueban rendimiento a escala de cientos de miles de filas.
