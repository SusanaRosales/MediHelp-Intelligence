# Guía de Medihelp Capacity Intelligence

Medihelp no reemplaza los sistemas del hospital. Observa el estado de cada recurso, deja que una persona identificada declare lo que ocurre y propone decisiones de capacidad que alguien con permiso aprueba.

Hay tres sistemas separados. Comparten el mismo núcleo, pero no comparten pantalla.

| Sistema | Dirección | Para qué sirve |
| --- | --- | --- |
| Control operativo | http://127.0.0.1:3000/control | Plano, gemelos, cupo e institución |
| Estación | http://127.0.0.1:3000/estacion?dispositivo=est-bloque | Identidad, cámara, mano y acciones del turno |
| Inteligencia | http://127.0.0.1:3000/inteligencia | Recomendaciones, escenarios y modelos |

`/` es la landing. Acceder al sistema abre `/login`, donde se elige un puesto. Al entrar, los otros sistemas desaparecen. `Cambiar puesto` vuelve a `/login`.

## Cómo se arranca

En la carpeta `backend`, con el entorno ya creado:

```text
.venv\Scripts\python.exe -m uvicorn medihelp.api.main:app --host 0.0.0.0 --port 8000
```

En otra terminal, dentro de `frontend`:

```text
npm run dev
```

La página queda en http://127.0.0.1:3000 y el motor en el puerto 8000.

Sin variables de entorno el motor usa SQLite en `backend/data/medihelp.db` y un reloj de la jornada de demostración, detenido a las 06:40 del 18 de noviembre de 2026. Para PostgreSQL y Redis:

```text
DATABASE_URL=postgresql+psycopg://medihelp:medihelp@localhost:5432/medihelp
REDIS_URL=redis://localhost:6379/0
```

`MEDIHELP_RELOJ=sistema` usa la hora real. `MEDIHELP_SECRETO` firma la sesión.

La primera vez, si la base está vacía, se carga el Hospital de demostración: 180 camas, 8 quirófanos, meta 85 % y banda 82–88 %. La ocupación de apertura es 142/180, 79 %.

Las pruebas, desde `backend`:

```text
.venv\Scripts\python.exe -m pytest tests -q
```

## Los tres sistemas

El estado real solo cambia en el núcleo, y solo después de un permiso vigente. Una recomendación no mueve una cama. Una aprobación sí, porque nace como una solicitud con autora humana.

**Control.** Muestra el plano y la banda. Cada celda abre el gemelo: código, área, estado, versión, restricciones e historial de eventos. El buscador de la derecha y la vista Gemelos listan camas, quirófanos, personal y equipos. El nombre del paciente se ve si la sesión puede asignar cama, confirmar atención, registrar, avalar, operar o egresar. Cupo responde si hay margen para una urgencia de un tipo de cama. No bloquea a quien ya está en la sede.

**Estación.** La cámara se queda en el puesto. La imagen no viaja al motor.

- La mano cuenta los dedos y resalta esa acción. Un número fuera de la lista no envía nada.
- El puño confirma las acciones que no son críticas. Iniciar cirugía y otras críticas piden una confirmación explícita. La credencial RFID es opcional y la institución la puede exigir por acción.
- Registrar este rostro guarda una plantilla solo en ese navegador, después de identificarse. La próxima vez la cámara propone la identidad y el servidor vuelve a comprobar el permiso.
- Si no hay cámara, la credencial y el toque siguen funcionando.

La primera apertura descarga los modelos de visión, así que hace falta red.

**Inteligencia.** Muestra una recomendación a la vez, con motivo, confianza e impacto. Aprobar o rechazar exige la sesión de alguien con esa responsabilidad, por ejemplo M. León (`rfid-leon`). El escenario compara ocupación actual, simulada y optimizada sin tocar los gemelos. Un modelo nuevo queda en espera hasta que Q. Nieto (`rfid-nieto`) lo aprueba.

## Personal

La página pública está en `/`. Acceder abre `/login` y ahí se elige un solo puesto. El alta, la baja y la gestión del personal corresponden a dev-Ascendra, dev-Paez y dev-Rosales. En Control → Institución, la credencial es el mismo nombre: `dev-Ascendra`, `dev-Paez` o `dev-Rosales`.

### Dar de alta

En Dar de alta se completan nombre, cargo, especialidad, identificación, credencial RFID, área y turno. Al guardar:

- queda la persona;
- se crea su credencial;
- se crea su gemelo de personal, en estado disponible.

La credencial RFID se muestra una sola vez. Hay que anotarla. El sistema guarda solo una huella, no el valor.

La identificación institucional no se puede repetir. Tampoco una credencial que ya use otra persona.

### Responsabilidades

Al elegir a alguien se ve lo que puede hacer. Asignar toma una responsabilidad del catálogo y, si hace falta, un área. Sin área, vale para todo el hospital. Dos personas del mismo cargo pueden tener listas distintas.

Quitar deja la asignación inactiva. La siguiente identificación ya no muestra esa acción, y el núcleo la rechaza aunque una pantalla vieja todavía la tuviera.

### Dar de baja y reactivar

Dar de baja no borra a la persona, ni sus tramos, ni su gemelo. Pasa a inactiva y el gemelo de personal queda no disponible. No puede identificarse ni ejecutar acciones nuevas. Su nombre sigue en lo ya escrito.

Reactivar la devuelve a activa y el gemelo vuelve a disponible.

### Delegar

Una delegación la crea quien posee esa responsabilidad, no cualquiera. Lleva destinatario, horas, motivo y, si se indica, área. Al vencer, deja de valer sola. Revocar la corta en el momento. No amplía lo que el delegante no tiene: no se puede delegar iniciar cirugía si uno mismo no puede iniciarla.

### Qué queda registrado

Cada alta, baja, cambio, asignación y delegación entra en el historial del cambio, al lado del formulario, con autor y hora. Los reportes de atención ya escritos no se reescriben.

## Gemelos

Un gemelo es la ficha viva de un recurso. El estado actual se lee en el control. El historial dice cómo se llegó ahí. Una corrección agrega un evento nuevo; no borra el anterior.

Desde el plano, una cama o un quirófano abre `/control/gemelo/...`. Desde Gemelos se filtra por tipo y por texto. Ahí están también las personas y los equipos, que no caben en el plano de camas.

## Jornada de demostración

En el control, con sesión de M. León o de A. Ruiz, la franja de simulación puede recorrer la jornada documentada: ingreso de Ana R. Soto, reserva de C-3-214, cirugía, limpieza y egreso. Los datos son sintéticos.

Credenciales de esa jornada, también visibles al elegir puesto si se entra por la estación:

| Persona | Credencial | Para qué |
| --- | --- | --- |
| M. León | `rfid-leon` | Cupos, aprobar recomendaciones |
| J. Herrera | `rfid-herrera` | Avalar hospitalización |
| L. Castro | `rfid-castro` | Registro y egreso |
| Dra. Pérez | `rfid-perez` | Cirugía en el bloque |
| Dr. Salas | `rfid-salas` | Anestesia |
| J. Ramírez | `rfid-ramirez` | Enfermería de cirugía |
| N. Ortiz | `rfid-ortiz` | Enfermería de medicina |
| C. Díaz | `rfid-diaz` | Limpieza del bloque |
| T. Mora | `rfid-mora` | Limpieza de medicina |
| dev-Ascendra | `dev-Ascendra` | Alta, baja y gestión del personal |
| dev-Paez | `dev-Paez` | Alta, baja y gestión del personal |
| dev-Rosales | `dev-Rosales` | Alta, baja y gestión del personal |
| A. Ruiz | `rfid-ruiz` | Simulación y correcciones, sin gestión de personal |
| Q. Nieto | `rfid-nieto` | Aprobar modelos |
| S. Vega | `rfid-vega` | Cupo de urgencia |

Puestos útiles: `torre-muro` abre el control. `est-bloque` es la estación quirúrgica, con cámara. `est-piso3` es enfermería de cirugía. `est-aseo-med` y `est-aseo-bloque` son limpieza.

## Límites

Medihelp administra capacidad: recursos, estados, identidad, permisos, predicción y recomendación. No asigna tratamientos ni produce diagnósticos. El alta clínica entra como un hecho declarado por personal autorizado o por el sistema de origen.

Los adaptadores de AS/400, DB2, Orbital y BMI traducen un registro ya extraído. No inventan la API del fabricante. Orbital y BMI permanecen detenidos hasta que el canal real esté documentado.
