# Auditoría técnica y mejoras de robustez

**Fecha:** 2026-12-09  
**Ámbito:** motor de predicción, persistencia local, lecturas de entrenamiento, pruebas y dependencias.  
**Datos revisados:** dataset demo sintético (`data/`); no se usaron datos de pacientes reales.

## Resultado

La suite cubre generación, integridad de datos, entrenamiento, predicción, registro de modelos, feedback, deriva,
supervivencia y aprendizaje incremental. Se ampliaron las pruebas para escritura concurrente, reemplazo atómico,
promoción de modelos inválidos y registros abiertos desde instancias independientes.

La persistencia local ahora evita filas CSV intercaladas, cabeceras duplicadas por escrituras simultáneas y archivos
JSON/CSV parcialmente escritos. Las operaciones de promoción y registro de versiones se serializan con un bloqueo por
archivo y vuelven a leer el registro vigente antes de modificarlo. La actualización de alertas también serializa
lectura-modificación-escritura. El ingreso de pacientes hipotéticos usa el mismo append seguro.

El entrenamiento limita las columnas leídas en `admissions_consolidated` y `stay_snapshots` a variables predictoras,
identificadores y tiempos requeridos. En el dataset demo los conjuntos seleccionados siguen siendo amplios: una
comparación local mostró una reducción de memoria del DataFrame final inferior al 1% (`admissions_consolidated`:
0,692 → 0,687 MiB; `stay_snapshots`: 3,882 → 3,860 MiB). Por tanto, esto reduce lectura/parsing de columnas sobrantes,
pero **no resuelve por sí solo** el uso de memoria para millones de filas.

## Cambios implementados

- `src/medihelp/storage.py`: bloqueo de archivo multiplataforma, append CSV con bloqueo y escritura atómica de texto/CSV.
- `src/medihelp/ml/feedback.py`: append concurrente seguro; actualización atómica de alertas y retorno `False` si falta el archivo.
- `src/medihelp/ml/registry.py`: guardado atómico; registro/promoción protegidos contra actualizaciones perdidas entre instancias; rechaza versiones inexistentes.
- `app/views/new_patient.py`: almacenamiento concurrente seguro de ingresos hipotéticos.
- `src/medihelp/ml/common.py`: `usecols` para evitar cargar columnas no consumidas y conservar `observation_time`, requerido por reentrenamiento.
- `src/medihelp/ml/common.py`, `src/medihelp/ml/survival.py`, `src/medihelp/ml/audit.py`: retirados filtros globales que ocultaban warnings no relacionados. Los avisos de dependencias ahora son visibles.
- Pruebas nuevas en `tests/test_storage.py` y `tests/test_models.py`.

## Verificación reproducible

Desde PowerShell en la raíz del repo:

```powershell
.\.venv\Scripts\python.exe -m compileall -q src app tests scripts
.\.venv\Scripts\python.exe -m pytest
uv pip check --python .venv\Scripts\python.exe
.\.venv\Scripts\medihelp validate --data-dir data
```

`python -m pip check` no está disponible en el entorno virtual actual porque no tiene instalado `pip`; `uv pip check`
es la verificación usada en este entorno.

### Resultado de esta auditoría

- `python -m pytest`: **47 passed** (87.77 s), sin fallos.
- `medihelp.validation.run_validation('data')`: **97/97 verificaciones aprobadas**.
- `uv pip check`: **118 paquetes compatibles**.
- `python -m compileall -q src app tests scripts`: correcto.
- `python -m medihelp --help`: correcto; los comandos CLI se cargan.
- Avisos visibles: 4 de Lifelines/pandas por compatibilidad futura y 2 de scikit-learn por clases ausentes en un fold temporal; ninguno bloquea la suite.
- QA funcional de navegador de las nueve vistas: ver [ui_qa_report.md](ui_qa_report.md).

## Hallazgos y acciones pendientes

### Persistencia de producción

Los bloqueos funcionan para procesos en una sola máquina y sistema de archivos local. No ofrecen coordinación fiable
entre varios hosts, volúmenes de red con semántica distinta ni réplicas de la aplicación. Para despliegue multiusuario
o multiinstancia, mover feedback, alertas, nuevos ingresos y metadatos del registro a una base de datos transaccional.
Los bloqueos laterales `.lock` son archivos auxiliares esperados.

### Datos de gran escala

El demo no sirve para demostrar rendimiento a 500 mil o 1 millón de atenciones. Para afirmar escalabilidad hace falta
medir generación, validación, entrenamiento, pico de RAM y tiempo de lectura con perfiles `scale_100k`, `scale_500k` y
`scale_1m`. La carga de snapshots para entrenamiento sigue siendo el mayor candidato a consumo de memoria. La siguiente
mejora recomendada es un flujo por particiones/Parquet y entrenamiento compatible con lotes, después de perfilar cada
objetivo para preservar splits temporales y etiquetas.

### Warnings de dependencias

La suite emite avisos de Lifelines sobre `datetime.utcnow()` y argumentos posicionales que cambiarán en pandas, además
de avisos de scikit-learn sobre clases predichas ausentes del conjunto real de prueba. No impiden completar las
pruebas. Los primeros provienen de Lifelines frente a las versiones instaladas; el aviso de scikit-learn señala una
clase poco representada en la partición temporal. Se mantienen visibles para evitar ocultar problemas. Revisar la
compatibilidad de Lifelines al actualizar dependencias y conservar diagnóstico por clase en evaluación.

### Alcance de validez

El dataset y las relaciones clínicas son sintéticos. Aprobar las pruebas verifica consistencia de software sobre las
reglas simuladas; no constituye validación clínica ni autoriza uso en decisiones asistenciales.

## Criterios mínimos para cambios futuros

1. Toda escritura compartida debe usar transacción/base de datos o las primitivas de `medihelp.storage`.
2. Un cambio de esquema debe actualizar `schema.py`, validadores, generador, UI y pruebas de roundtrip.
3. Los cambios en datasets deben preservar separación temporal, agrupación por atención y el contrato anti-fuga de
   `features.py`.
4. Una afirmación de rendimiento debe incluir escala, hardware, tiempo y pico de memoria, comparados con una línea base.
