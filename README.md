# Medihelp Capacity Intelligence

Plataforma de inteligencia y gestión de capacidad hospitalaria. Observa camas, quirófanos, personal y equipos mediante gemelos digitales, deja que una persona identificada declare lo que ocurre y propone decisiones que alguien con permiso aprueba.

No reemplaza el sistema de información del hospital. No asigna tratamientos ni produce diagnósticos. Un tratamiento o un procedimiento entra como un hecho declarado por personal autorizado. El alta clínica entra como un hecho declarado por personal autorizado o por el sistema de origen.

Hay tres sistemas separados. Comparten el mismo núcleo y no comparten pantalla.

El motor es un **monolito modular**: se despliega como un solo proceso, con una imagen y una base de datos, y por dentro se divide en módulos por capas cuyas dependencias solo bajan. La prueba `backend/tests/test_arquitectura.py` lo comprueba en cada corrida. El detalle está en [docs/arquitectura/monolito-modular.md](docs/arquitectura/monolito-modular.md).

| Sistema | Ruta | Para qué sirve |
| --- | --- | --- |
| Control operativo | `/control` | Plano, gemelos, cupo e institución |
| Estación | `/estacion?dispositivo=est-bloque` | Identidad, cámara, mano y acciones del turno |
| Inteligencia | `/inteligencia` | Recomendaciones, escenarios y modelos |

La página pública está en `/`. **Acceder al sistema** abre `/login`, donde se elige un solo puesto. `Cambiar puesto` vuelve a `/login`.

| Atajo | Destino |
| --- | --- |
| `/dashboard` | Control operativo |
| `/identity` | Estación del bloque quirúrgico |
| `/admin` | Institución, dentro de Control |
| `/privacidad` | Aviso sobre datos sintéticos |

El estado real solo cambia en el núcleo, después de una solicitud de alguien con permiso vigente. Una recomendación no mueve una cama. Una aprobación sí, porque nace como una solicitud con autora humana.

## Requisitos

- Python 3.12 o posterior
- Node.js 20 o posterior
- npm

Opcionales, según el entorno:

- PostgreSQL, con `DATABASE_URL`
- Redis, con `REDIS_URL`
- OR-Tools, scikit-learn y la visión local del servidor, como extras de instalación

Sin esas variables el motor usa SQLite en `backend/data/medihelp.db` y no publica en Redis.

## Arranque

En la carpeta `backend`:

```text
cd backend
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[dev,optimizacion,modelos]"
.venv\Scripts\python.exe -m uvicorn medihelp.api.main:app --host 0.0.0.0 --port 8000
```

En otra terminal, dentro de `frontend`:

```text
npm install
npm run dev
```

La página queda en http://127.0.0.1:3000 y el motor en el puerto 8000. El puerto del motor también se puede fijar con `PORT`.

En Linux o macOS el intérprete del entorno es `.venv/bin/python`.

La primera vez, si la base está vacía, se carga el hospital de demostración: 180 camas, 8 quirófanos, meta de ocupación 85 % y banda 82–88 %. La apertura queda en 142/180, un 79 %. El reloj de esa jornada está detenido a las 06:40 del 18 de noviembre de 2026, en `America/Bogota`. Los datos son sintéticos.

Si la base ya existía, reinicie el motor después de actualizar el código para que queden activos los administradores de personal.

## Variables de entorno

| Variable | Uso |
| --- | --- |
| `DATABASE_URL` | Conexión SQLAlchemy. Por defecto, SQLite en `data/medihelp.db`. |
| `REDIS_URL` | Publicación operativa. Ejemplo: `redis://localhost:6379/0`. |
| `MEDIHELP_RELOJ` | Con el valor `sistema`, usa la hora real. Sin ella, usa el reloj de la jornada de demostración. |
| `MEDIHELP_SECRETO` | Firma la sesión. En desarrollo hay un valor local; en un despliegue hay que definir uno propio. |
| `PORT` | Puerto del motor. Por defecto, `8000`. |

Ejemplo de Postgres:

```text
DATABASE_URL=postgresql+psycopg://medihelp:medihelp@localhost:5432/medihelp
```

No suba `.env` al repositorio. `backend/data/*.db` ya está ignorado.

## Personal

El alta, la baja y la gestión del personal corresponden solo a estas tres credenciales, en Control → Institución:

| Persona | Credencial |
| --- | --- |
| dev-Ascendra | `dev-Ascendra` |
| dev-Paez | `dev-Paez` |
| dev-Rosales | `dev-Rosales` |

Dar de baja no borra historial. La persona pasa a inactiva y su gemelo queda no disponible. La credencial RFID se muestra una sola vez al crearla; el sistema guarda una huella, no el valor.

El resto de la jornada de demostración, con puestos y credenciales de turno, está en [docs/GUIA.md](docs/GUIA.md).

## Qué hace cada sistema

**Control.** Muestra el plano y la banda de ocupación. Cada cama o quirófano abre una ficha a la derecha: estado, versión y últimos eventos. La ficha completa está en `/control/gemelo/...`. El filtro Pacientes abre el gemelo del paciente y la descarga de su historia clínica en PDF. Cupo responde si hay margen para una urgencia de un tipo de cama. No bloquea a quien ya está en la sede. La ocupación útil es camas ocupadas sobre camas dotadas, menos bloqueadas y en mantenimiento.

**Estación.** La cámara se queda en el puesto. La imagen no viaja al motor. El flujo completo está en [docs/estacion-gestos-gemelo.md](docs/estacion-gestos-gemelo.md).

- La cámara se muestra en espejo y un recuadro marca el rostro detectado.
- La mano cuenta los dedos y resalta esa acción.
- El puño confirma la fila elegida. No abre un formulario: el título de la fila es el registro. Si exige RFID, se acerca la credencial y no hay campo para escribir. La institución puede cambiar la exigencia por acción en Control → Institución (`POST /api/institucion/acciones/{accion}` con `exige_rfid`).
- Registrar un rostro guarda la plantilla solo en ese navegador, después de identificarse.
- Sin cámara, la credencial y el toque siguen funcionando.

La primera apertura de la estación descarga los modelos de visión, así que hace falta red.

**Inteligencia.** Muestra una recomendación a la vez, con motivo, confianza e impacto. Aprobar o rechazar exige una sesión con esa responsabilidad. El escenario compara ocupación actual, simulada y optimizada sin tocar los gemelos. Un modelo nuevo queda en espera hasta que alguien con permiso de modelos lo aprueba.

## Recorrido del paciente

La fase 1 mide los tiempos del paciente de punta a punta:

portería → admisiones → sala de preparación → quirófano (entrada del paciente, inicio de cirugía, fin de cirugía, salida del paciente) → recuperación → salida ambulatoria u hospitalización → alta médica → boleta de salida → verificación de facturación → egreso de enfermería → traslado por camillero → salida de la clínica.

- Cada hito es un evento del núcleo. Lo produce una acción del catálogo, con su permiso, o una lectura RFID de un punto de control (`origen: rfid`, con `punto`).
- El hito guarda la hora, la fuente, el canal, la confianza y si fue automático o manual. El catálogo de hitos es configurable por institución.
- `GET /api/reporte/{episodio}` incluye el campo `recorrido`, con los hitos, la duración de cada tramo, el total, los hitos pendientes y el retraso de inicio de la cirugía.
- La torre alerta cuando una cirugía programada no ha iniciado y ya pasó el margen (`margen_inicio_cirugia`, 15 min por defecto), cuando una cirugía inició más tarde que ese margen y cuando un alta médica lleva más de `alta_sin_salida` minutos (120 por defecto) sin salida física.
- Los umbrales de las alertas se configuran con `POST /api/institucion/recorrido/{codigo}`.
- `POST /api/simulacion/recorridos` (permiso de simulación) genera recorridos completos con datos sintéticos. Los tiempos por tramo son realistas: hay cirugías que empiezan tarde, retrasos que pasan a la siguiente cirugía del mismo quirófano, esperas largas de facturación y pacientes hospitalizados que salen al día siguiente. Con la misma semilla, los tiempos se repiten.

## Estructura

```text
backend/                Motor en Python (FastAPI)
  medihelp/
    api/            HTTP
    contratos/      objetos compartidos
    institucion/    personas, áreas, responsabilidades y semilla
    identidad/      credencial y pase
    conexion/       adaptadores
    nucleo/         eventos, gemelos, reglas y ocupación
    torre/          plano y fichas del control
    estacion/       acciones del puesto
    historia/       tratamientos, procedimientos, gemelo del paciente y PDF
    inteligencia/   estimación, política y optimización
    reporte/        informes ya escritos
    simulacion/     jornada sintética
    recorrido/      hitos del paciente y duración de cada tramo
  tests/            pruebas del motor
  pyproject.toml
  Dockerfile
frontend/               Next.js: landing y los tres sistemas
docs/                   Idea, guía, contrato funcional y decisiones técnicas
  arquitectura/         Monolito modular: capas, módulos y reglas
  adr/                  Registro de decisiones de arquitectura
  referencia/           PDF de la postulación y de la propuesta
docker-compose.yml      Postgres, Redis, motor y web
```

Los estilos de la landing viven en un módulo propio y no sustituyen los del control, la estación ni la inteligencia.

## Pruebas y compilación

Desde `backend`:

```text
.venv\Scripts\python.exe -m pytest tests -q
```

```text
cd frontend
npm run build
```

## Extras de Python

Desde `backend`:

```text
.venv\Scripts\python.exe -m pip install -e ".[optimizacion,modelos,vision,dev]"
```

| Extra | Para qué |
| --- | --- |
| `optimizacion` | OR-Tools, escenarios de camas y quirófanos |
| `modelos` | scikit-learn y NumPy |
| `vision` | OpenCV y MediaPipe en el servidor. La estación del navegador no depende de este extra |
| `dev` | pytest y httpx |

## Integración

RFID, BLE, APIs, bases de datos, sistemas legados, HL7, FHIR y el sistema de información hospitalaria son capacidades de la arquitectura. Un conector se enciende cuando el canal real está documentado. Esta demostración no certifica una conexión en producción.

Los adaptadores de AS/400, DB2, Orbital y BMI traducen un registro ya extraído. No inventan la API del fabricante. Orbital y BMI permanecen detenidos hasta que el canal real esté documentado.

## Documentos

| Archivo | Contenido |
| --- | --- |
| [docs/GUIA.md](docs/GUIA.md) | Arranque, credenciales, personal, gemelos y límites de uso |
| [docs/IDEA.md](docs/IDEA.md) | Problema de capacidad y flujo de la atención |
| [docs/DOCUMENTATION.md](docs/DOCUMENTATION.md) | Contrato funcional |
| [docs/TECH_IDEA.md](docs/TECH_IDEA.md) | Decisiones técnicas |
| [docs/arquitectura/monolito-modular.md](docs/arquitectura/monolito-modular.md) | Capas, módulos, reglas y cómo se comprueban |
| [docs/adr/0001-monolito-modular.md](docs/adr/0001-monolito-modular.md) | Por qué un monolito modular |

## Límite

Medihelp administra capacidad: recursos, estados, identidad, permisos, predicción y recomendación. La decisión operativa permanece en una persona autorizada.
