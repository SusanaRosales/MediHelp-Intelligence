# TECH_IDEA — Medihelp Capacity Intelligence

Idea técnica del programa completo. La idea operativa de los tres sistemas, el gemelo digital y el reporte vivo de la atención está en `DOCUMENTATION.md`. Este documento dice cómo se construye esa idea: en qué capas se parte, qué información pasa de una capa a la otra, con qué lenguajes se automatiza, cómo se sostiene la rapidez y la confiabilidad, cómo entran las cámaras, cómo es la página web y cómo el mismo programa simula un hospital en marcha con la tecnología que la institución ya tiene.

La meta operativa que ordena las decisiones de capacidad es mantener el hospital cerca del **85 %** de ocupación gestionada, con una banda de confort del **82 % al 88 %**. Ese margen existe para el paciente: cama del tipo correcto, limpieza terminada, personal con carga sostenible y cupo para una urgencia. El egreso clínico lo declara el personal autorizado. El programa persigue el 85 % moviendo la oferta —limpieza, asignación, programación y dotación—, con una persona que aprueba lo importante.

---

## Lectura en una página

El programa es uno solo. Tiene una página web y un motor. Por dentro se lee en nueve capas. Cada capa tiene un trabajo, un lenguaje y un dato de salida. La siguiente capa consume ese dato y no el interior de la anterior.

| Capa | En una frase | Publica |
| --- | --- | --- |
| 1. Institución | Define el hospital: recursos, personas, responsabilidades y la meta del 85 %. | Configuración vigente |
| 2. Conexión | Traduce lo que ya existe (RFID, BLE, AS/400, DB2, Orbital, BMI y estándares) a un hecho interno. | Hecho externo |
| 3. Identidad | Dice quién actúa y si esa responsabilidad está vigente ahora. | Permiso efectivo |
| 4. Núcleo | Graba el evento y actualiza el gemelo. Es la única capa que cambia el estado del hospital. | Evento y estado del gemelo |
| 5. Reporte | Arma la atención del episodio, tramo a tramo. | Reporte vivo |
| 6. Torre de control | Muestra el hospital del turno y envía mandos de quien gestiona cupos. | Solicitud de acción |
| 7. Estación | En el punto de trabajo identifica a la persona, ofrece sus acciones y confirma con RFID o gesto. | Solicitud de acción |
| 8. Inteligencia | Estima las próximas horas y propone cómo volver a la banda del 85 %. | Predicción y recomendación |
| 9. Simulación | Alimenta el mismo conducto de la conexión con una jornada realista, en una institución aparte. | Hechos con marca de simulación |

Los tres sistemas de `DOCUMENTATION.md` se apoyan así:

- El **control en tiempo real** es la torre. Lee el núcleo y la inteligencia.
- La **identidad y el flujo** son la identidad más la estación, cámaras incluidas.
- La **inteligencia predictiva y prescriptiva** es la capa 8. Lee el núcleo y escribe propuestas. El estado real cambia cuando una persona aprueba y el núcleo graba el evento.

```mermaid
flowchart TD
  inst["1 Institucion<br/>meta 85 por ciento, responsabilidades, recursos"]
  conx["2 Conexion<br/>RFID BLE AS/400 DB2 Orbital BMI"]
  sim["9 Simulacion<br/>misma entrada, otra institucion"]
  idn["3 Identidad<br/>permiso efectivo"]
  nuc["4 Nucleo<br/>evento y gemelo"]
  rep["5 Reporte vivo"]
  tor["6 Torre de control"]
  est["7 Estacion y camaras"]
  int["8 Inteligencia"]

  inst --> idn
  inst --> nuc
  inst --> int
  inst --> tor
  sim --> conx
  conx --> nuc
  est --> idn
  tor --> idn
  idn --> nuc
  nuc --> rep
  nuc --> tor
  nuc --> est
  nuc --> int
  int --> rep
  int --> tor
  int --> est
```

Una solicitud de acción nace en la torre o en la estación, pasa por identidad y, si el permiso está vigente, el núcleo graba el evento. A partir de ese evento se actualizan el gemelo, la torre, las otras estaciones, el reporte y, en su propio ritmo, la inteligencia.

---

## El programa completo

Hay un solo producto. La página web, las estaciones, la administración de responsabilidades, los conectores, el reporte y la simulación viven en ese producto. Agregar una cama, quitar un permiso o cambiar quién puede iniciar una cirugía se hace desde la página, en la capa de institución. Ese cambio queda vigente en la siguiente acción. No hace falta un despliegue nuevo ni tocar código.

Por dentro, el programa se lee como carpetas con una responsabilidad cada una:

```text
medihelp/
  institucion/     recursos, personas, responsabilidades, meta de ocupacion
  conexion/        un adaptador por sistema que el hospital ya tiene
  identidad/       quien es y que puede hacer en este instante
  nucleo/          eventos, gemelos, reglas de paso entre estados
  reporte/         la atencion que crece con cada registro
  inteligencia/    prediccion, recomendacion, simulacion de escenarios
  simulacion/      jornada realista sobre una institucion de demostracion
  web/             la pagina: torre, estacion, decision, reporte, institucion
```

Cada carpeta se entiende sin abrir las demás: publica un objeto con nombre y consume objetos con nombre. Esos objetos son el contrato.

| Objeto | Quién lo escribe | Quién lo lee | Qué trae |
| --- | --- | --- | --- |
| Configuración vigente | Institución | Identidad, núcleo, torre, inteligencia | Áreas, camas, estados permitidos, responsabilidades, meta 85 %, banda 82–88 %, dispositivos, conectores activos |
| Hecho externo | Conexión o simulación | Núcleo, como actor de sistema con permiso acotado | Origen, hora de origen, tipo, identificadores externos, carga ya traducida |
| Solicitud de acción | Torre o estación | Identidad y luego núcleo | Persona, dispositivo, acción, recurso, datos pedidos por esa acción |
| Permiso efectivo | Identidad | Núcleo | Permitido o rechazado, responsabilidad usada, vigencia, delegación si aplica |
| Evento | Núcleo | Reporte, torre, estación, inteligencia | Hora, autor, acción, recurso, estado anterior, estado nuevo, fuente, resultado |
| Estado del gemelo | Núcleo | Torre, estación, inteligencia | Foto actual del recurso, versión, hora |
| Tramo | Reporte | La página del episodio | Hecho, anotación de inteligencia o decisión humana |
| Predicción | Inteligencia | Reporte y torre | Estimación, hora, versión del modelo, confianza |
| Recomendación | Inteligencia | Torre, estación y reporte | Acción propuesta, motivo, efecto sobre el 85 %, confianza, recursos |
| Señal de estación | Cámara o lector, en el dispositivo | Estación | Número de gesto o resultado de identidad. La imagen se queda en el dispositivo |

---

## Confort del paciente y banda del 85 %

La ocupación que el programa gestiona se calcula sobre camas que de verdad se pueden ofrecer:

**Ocupación gestionada = camas ocupadas / (camas dotadas − bloqueadas − en mantenimiento).**

Con 180 camas dotadas y ninguna bloqueada ni en mantenimiento, el centro de la banda es el 85 %: **153 camas ocupadas**. La banda de confort va de **148 a 158** (82 % a 88 %). Esos números salen de la configuración del hospital. Otro hospital carga los suyos en la capa de institución y la torre muestra su propia banda.

El 15 % que queda fuera del centro de la banda es cupo de confort y de seguridad:

- Urgencias que llegan sin programación.
- Camas que ya tuvieron egreso y todavía están en limpieza. Cuentan aparte hasta que la limpieza cierra.
- Desajuste de tipo de cama: una cama libre del tipo incorrecto no se ofrece como si resolviera la espera.
- Carga de enfermería dentro del tope que el hospital configuró por área.
- Una cama de aislamiento o de contingencia que la institución decidió reservar.

La inteligencia usa esa banda como restricción. Sus recomendaciones salen de cuatro palancas, todas de oferta y de organización:

1. Qué limpieza conviene cerrar primero para recuperar una cama del tipo que la espera necesita.
2. A qué cama asignar un ingreso, prefiriendo tipo y área correctos.
3. Cómo ordenar el bloque quirúrgico descontando preparación y limpieza, para que la recuperación no desborde el piso.
4. Qué cobertura de personal falta si la ocupación prevista se acerca al techo de la banda.

Si el pronóstico de las próximas horas supera el **90 %**, la torre muestra una recomendación temprana: abrir camas de contingencia ya configuradas, reprogramar electivos o llamar cobertura. Una persona con esa responsabilidad la aprueba. Si un área está en 92 % y otra en 76 %, la recomendación puede ser un traslado interno cuando mejora el cuidado y alguien lo aprueba. El porcentaje del hospital se lee junto con el de cada área. Un área puede estar por encima de 85 % mientras el conjunto sigue en banda y la carga de personal aguanta.

El confort del paciente queda escrito como reglas de la recomendación:

- La cama propuesta coincide con el tipo y el área que el episodio necesita.
- La limpieza configurada termina antes de volver a ofrecer la cama.
- La carga de enfermería del área permanece bajo el tope.
- Un traslado interno se propone cuando mejora la ubicación del cuidado, y queda a la espera de aprobación.
- El tiempo de espera de cama se muestra como hecho del reporte, para que la gestión vea la demora real.

El alta clínica entra al programa como un hecho declarado por personal autorizado o por el sistema clínico de origen, a través de la conexión. A partir de ese hecho el núcleo pasa la cama a pendiente de limpieza. La meta del 85 % organiza la oferta alrededor de ese hecho.

En la torre, la banda se lee como un instrumento: centro 85 %, zona de confort 82–88 %, aviso a partir de 90 % y aviso de holgura cuando un área cae por debajo del piso que el hospital fijó y el personal quedó repartido de más. El color acompaña el número. El número y la hora van primero.

---

## Capa 1 — Institución

**Qué hace.** Guarda la forma de este hospital y la deja vigente para las demás capas. Aquí se agregan, editan, desactivan y reactivan personas; se crean y se retiran responsabilidades; se arman roles; se delega una función con inicio, fin, alcance y motivo; se dan de alta camas, habitaciones, áreas y quirófanos; se eligen los estados operativos; se fija la meta de ocupación y la banda; se registran estaciones, lectores RFID, cámaras y conectores.

**De qué depende.** De quien administra el programa, identificado por la capa 3. Una persona que administra responsabilidades no recibe con eso permisos clínicos.

**Qué entrega.** La configuración vigente. Identidad la consulta para armar el permiso. El núcleo la consulta para saber si un paso de estado está permitido. La torre la consulta para dibujar el plano y la banda del 85 %. La inteligencia la consulta para optimizar dentro de esas reglas.

**Qué lenguaje.** Python en el motor, con los registros en PostgreSQL. La página de administración está en TypeScript.

Un cambio de responsabilidad se guarda con autor, hora y valor anterior. La siguiente solicitud de acción ya usa el valor nuevo. Las acciones ya registradas permanecen en el historial de la persona, también si después se la desactiva.

Ejemplos de lo que se administra aquí, sin salir del programa:

- Agregar a una médica y asignarle la responsabilidad «iniciar cirugía» solo en el bloque quirúrgico y solo en su turno.
- Quitar esa responsabilidad. La estación deja de mostrarla y el núcleo la rechaza.
- Delegarla cuatro horas a otra médica, con motivo. Al vencer, desaparece sola.
- Subir la banda de un área de hospitalización o marcar camas de contingencia que solo entran cuando alguien aprueba abrirlas.
- Desactivar un conector. La torre muestra la hora del último hecho de esa fuente.

Nada de esto va escrito en el código: ni el número de camas, ni los nombres de área, ni la lista de responsabilidades.

---

## Capa 2 — Conexión

**Qué hace.** Habla con los sistemas y dispositivos que el hospital ya opera, y los traduce al hecho interno. El núcleo permanece igual si mañana se agrega otro fabricante: se suma un adaptador.

Canales previstos, uno por adaptador, encendidos solo cuando la institución los configura:

| Adaptador | Recurso que el hospital ya tiene | Hecho interno que puede aportar |
| --- | --- | --- |
| RFID | Credenciales y lectores ya instalados | Identificación en estación y confirmación de una acción crítica |
| BLE | Marcas de equipos, si el hospital las usa | Equipo visto en un área, como pista de ubicación operativa |
| DB2 | Base institucional IBM | Censo, camas o movimientos que esa base ya guarda, leídos con consulta |
| AS/400 | Aplicaciones de admisión y hospitalización | Ingresos, egresos y movimientos exportados o leídos por el canal que ese equipo ya ofrezca |
| Orbital | Sistema institucional ya nombrado | Hechos que su interfaz documentada entregue, cuando se confirme el canal real |
| BMI | Sistema institucional ya nombrado | Igual que Orbital: el adaptador espera el canal documentado |
| HL7 v2 / FHIR | Donde el hospital ya intercambia mensajería clínica | Ingreso, egreso o traslado como hecho de episodio |
| Archivo o webhook | Intercambios por archivo o aviso | El mismo hecho interno, con la fuente indicada |

El diseño exacto de cada registro legado se documenta con el hospital antes de encender el conector en vivo. Hasta entonces el adaptador existe, se prueba con la simulación y muestra en la página su estado: activo, retrasado o detenido. El programa no inventa una API para AS/400, DB2, Orbital o BMI.

**De qué depende.** De la configuración (qué conector está activo y cada cuánto se lee) y del canal real. Entrega hechos al núcleo con un actor de sistema cuyo permiso es solo el de incorporar hechos de esa fuente.

**Qué entrega.** Un hecho externo con origen, hora de origen, tipo e identificadores. Si el mismo hecho llega dos veces, el núcleo lo reconoce y no mueve el gemelo otra vez.

**Qué lenguaje.** Python. Cada adaptador es un módulo pequeño con la misma forma: leer, traducir, entregar, anotar el error, reintentar. La consulta a DB2 es SQL de lectura. El núcleo no abre una conexión a DB2 por su cuenta.

Cuando dos fuentes discrepan, gana la regla de la institución: cada dato tiene un sistema responsable. La página muestra el conflicto para que una persona lo resuelva. Una actualización externa no reemplaza un estado crítico —una cirugía en curso, una cama ocupada— sin esa regla.

---

## Capa 3 — Identidad

**Qué hace.** Responde una sola pregunta: esta persona, en este dispositivo, en este instante, ¿tiene vigente la responsabilidad de esta acción sobre este recurso?

La identificación llega por el medio que la estación tenga: lectura RFID, credencial, código QR, usuario y contraseña, segundo factor, o reconocimiento facial si la institución lo encendió. El resultado de la cámara es una señal. La autorización la calcula esta capa en el servidor, mirando la configuración vigente: cargo, especialidad, área, turno, recurso, operación, delegaciones no vencidas y revocaciones.

**De qué depende.** De la configuración de la capa 1 y de la señal de la estación o del lector RFID. También del estado del recurso, que le pide al núcleo, porque una responsabilidad válida no alcanza si el quirófano está en mantenimiento.

**Qué entrega.** El permiso efectivo: permitido o rechazado, con la responsabilidad que se usó. El núcleo solo graba un evento de persona si recibe un permiso permitido. El rechazo también queda registrado, como intento, y puede aparecer en el reporte del episodio si la acción lo tocaba.

**Qué lenguaje.** Python, en cada solicitud. La página puede ocultar un botón. Quien decide es esta capa.

Responsabilidades de referencia, todas editables en el programa:

| Responsabilidad | Quién suele tenerla | Efecto en el núcleo |
| --- | --- | --- |
| Registrar paciente | Administración | Abre el episodio y el reporte |
| Asignar cama | Gestión de cupos | Reserva o asigna el gemelo de la cama |
| Confirmar atención | Enfermería | Pasa la cama reservada a ocupada |
| Iniciar y cerrar cirugía | Médico autorizado y asignado | Mueve el quirófano y la disponibilidad de quien participa |
| Participar en anestesia | Anestesiólogo asignado | Registra su participación |
| Iniciar y cerrar limpieza | Limpieza del área | Mueve la cama o el quirófano en el ciclo de aseo |
| Mantener equipo o cama | Mantenimiento | Saca el recurso de la oferta y lo devuelve tras validación |
| Aprobar recomendación | Gestión con esa responsabilidad | Convierte una propuesta en solicitud de acción |
| Administrar responsabilidades | Administración de la plataforma | Cambia la capa 1 |

Una misma profesión no implica la misma lista. Dos médicas del mismo servicio pueden diferir si una tiene turno en quirófano y la otra no.

---

## Capa 4 — Núcleo

**Qué hace.** Es el corazón operativo. Recibe una solicitud ya autorizada o un hecho externo permitido, comprueba que el paso de estado exista para ese tipo de recurso, graba el evento y publica el estado nuevo del gemelo. Torre, estaciones, reporte e inteligencia leen a partir de aquí.

El estado de una cama, un quirófano, una persona en turno o un equipo se reconstruye con su historial de eventos. La foto rápida vive en memoria para que la torre sea inmediata. Si esa memoria se reinicia, se rehace desde los eventos.

Pasos que el hospital puede encadenar, porque están en la configuración y no en un caso especial del código:

- Egreso declarado → cama pendiente de limpieza → entra a la lista del personal de aseo del área.
- Limpieza cerrada → disponible, o pendiente de inspección si el área lo exige.
- Mantenimiento iniciado → el recurso sale de la oferta. Mantenimiento validado → vuelve según la regla del área.
- Cirugía iniciada → quirófano en cirugía y participantes en cirugía. Cirugía cerrada → limpieza o recuperación, y se calcula la próxima ventana.

Esos encadenamientos mueven estados operativos. El alta clínica llega como hecho de una persona autorizada o del sistema de origen.

**De qué depende.** Del permiso efectivo, de las reglas de estado de la institución y del hecho. Dos solicitudes simultáneas sobre la misma cama se resuelven con la versión del gemelo: la primera compatible gana; la segunda recibe el estado ya cambiado y se rechaza si ya no aplica. El rechazo queda escrito.

**Qué entrega.** El evento y el estado del gemelo. Los publica de inmediato a la torre y a las estaciones. El reporte y la inteligencia los consumen a continuación.

**Qué lenguaje.** Python (FastAPI para la API, reglas de estado en módulos pequeños). PostgreSQL guarda el evento. Redis guarda la foto del gemelo y avisa a la web por un canal de tiempo real.

Cada evento lleva identificador único de la solicitud. Repetir la misma solicitud no produce un segundo cambio.

---

## Capa 5 — Reporte

**Qué hace.** Mantiene el relato operativo de cada episodio. Al primer registro nace el reporte. Cada evento de ese episodio agrega un tramo, en orden. Los tramos anteriores permanecen. Una corrección llega como tramo compensatorio.

Los tramos son de tres clases, y la página los muestra distintos:

- **Hecho**, salido del núcleo: asignación, inicio, cierre, limpieza, mantenimiento.
- **Anotación**, salida de la inteligencia: predicción o recomendación, marcada como estimación o propuesta.
- **Decisión**, salida de una persona: aprobación, rechazo o confirmación crítica, ligada a la propuesta o a la acción.

**De qué depende.** De los eventos del núcleo y de las predicciones, recomendaciones y decisiones que la inteligencia y la identidad asocian al episodio. No escribe gemelos. El presente del episodio se consulta al núcleo. El pasado es la lista de tramos.

**Qué entrega.** El reporte abierto, legible en cualquier momento, y la versión de lectura cuando el egreso cierra el episodio. La duración real, las esperas entre estados y la distancia entre lo estimado y lo ocurrido quedan disponibles para la inteligencia.

**Qué lenguaje.** Python para armar el tramo al recibir el evento. PostgreSQL para guardarlo. La lectura en la web es TypeScript, con tipografía de documento.

---

## Capa 6 — Torre de control

**Qué hace.** Es la página del turno. Muestra el plano de camas y habitaciones, el bloque quirúrgico, el personal operativo, las alertas y la banda del 85 %. Quien tiene permiso asigna, libera, cambia un estado, registra mantenimiento y abre el reporte de un episodio.

**De qué depende.** De la foto de los gemelos, de la configuración (plano, meta, umbrales) y de las recomendaciones. Cuando la persona actúa, esta capa solo emite una solicitud. Identidad y núcleo deciden si ocurre.

**Qué entrega.** Solicitudes de acción y la vista que el turno está mirando. La disponibilidad estimada que se ve al abrir una cama viene de la inteligencia; la torre la muestra como estimación, al lado del estado real.

**Qué lenguaje.** TypeScript, en la página. El aviso de cambio llega por canal en tiempo real desde Redis. La torre no recalcula el hospital en el navegador: dibuja el estado que el núcleo ya publicó.

---

## Capa 7 — Estación y cámaras

**Qué hace.** Es la interfaz del punto de atención: tablet, kiosco o pantalla junto al quirófano, al puesto de enfermería, a limpieza o a mantenimiento. Identifica a la persona, pide a identidad la lista de acciones de esa sesión, numera esas acciones y ejecuta la que la persona confirma.

La cámara de la estación tiene dos usos, ambos sobre el personal que está usando la estación:

1. **Reconocimiento facial, opcional.** La institución lo enciende por estación. Hace falta consentimiento, almacenamiento protegido de la plantilla y otro modo de entrada en la misma pantalla: RFID, credencial, QR o clave. El rostro acelera la identificación. La responsabilidad se comprueba igual en el servidor.
2. **Gesto de la mano.** Con la lista ya filtrada por permisos, la persona indica un número con los dedos. La estación resalta esa acción y pide confirmación. La confirmación de una acción crítica se cierra con RFID o con un control físico de la estación.

La imagen se procesa en el propio dispositivo de la estación. Hacia el motor sale una señal: identidad propuesta o número de gesto. El video no entra al núcleo, ni al reporte, ni a la base operativa.

Las cámaras de este programa se instalan en la zona de la estación de trabajo, orientadas a quien se identifica. Las habitaciones y el paciente quedan fuera de ese encuadre. El confort del paciente incluye esa reserva: la capacidad se gestiona sin convertir la habitación en un punto de observación por cámara.

Si la luz o el ángulo fallan, la misma lista se toca en pantalla. Un gesto que no corresponde a un número de la lista no envía ninguna solicitud.

**De qué depende.** De identidad para la lista y el permiso, del núcleo para el estado de los recursos asignados, y de la configuración para saber si esa estación tiene cámara, lector RFID o ambos.

**Qué entrega.** La solicitud de acción, con dispositivo, persona y resultado de la confirmación. El núcleo graba el evento. La torre se actualiza. El reporte suma el tramo.

**Qué lenguaje.** TypeScript en la interfaz de la estación. Python con OpenCV y MediaPipe en el proceso local de visión, junto a la cámara. Ese proceso local no abre la base del hospital. Habla con el motor solo para entregar la señal y para recibir la lista de acciones ya autorizada.

Flujo de una acción en estación:

1. La persona llega. Presenta la credencial RFID o el rostro, si esa estación tiene el reconocimiento encendido.
2. Identidad devuelve nombre, rol y acciones vigentes, cada una con un número de sesión.
3. La persona dice el número con la mano o lo toca.
4. La estación resalta la acción.
5. Si la acción es crítica, pide confirmación con RFID.
6. Identidad vuelve a comprobar permiso, asignación y estado del recurso.
7. El núcleo graba el evento y mueve los gemelos.
8. La torre, el reporte y las demás estaciones reciben el cambio.

Ejemplo. La doctora Pérez se identifica en la estación del bloque. Ve sus cirugías de la sesión. Indica el número de la cirugía programada. Confirma el inicio con la credencial. El núcleo pasa el quirófano a en cirugía, la pasa a ella a en cirugía, la torre mueve esa sala en el plano y el reporte del episodio suma el tramo con hora, dispositivo y confirmación.

---

## Capa 8 — Inteligencia

**Qué hace.** Lee el historial y la foto actual, estima demanda, estancia, ocupación, duración quirúrgica, personal y equipos, y propone acciones para mantener la ocupación gestionada dentro de la banda. También compara escenarios —más demanda, quirófanos en mantenimiento, cirugías más largas, menos enfermería— sin tocar los gemelos reales.

**De qué depende.** De los eventos y gemelos, en lectura, y de la meta y las restricciones de la institución: tipos de cama, descansos, competencias, tiempos de limpieza, tope de carga, camas de contingencia. Una recomendación cita los hechos que la sostienen.

**Qué entrega.** Predicciones y recomendaciones, con motivo, recursos, beneficio esperado, riesgos, confianza e impacto en la banda del 85 %. El reporte las guarda como anotaciones. La torre las pone en la cola de decisiones. El estado del hospital cambia cuando una persona aprueba y el camino habitual —solicitud, permiso, evento— termina en el núcleo.

Los modelos se versionan. Una versión nueva queda en espera hasta que una persona con esa responsabilidad la aprueba para producción. El programa compara después la estimación con lo que el reporte cerró.

**Qué lenguaje.** Python. Modelos intercambiables con scikit-learn o XGBoost según el dato disponible. La optimización de la banda, las limpiezas y el bloque quirúrgico usa OR-Tools. El cálculo corre en su propio ritmo, cada cinco o quince minutos y al cerrar eventos que cambian la oferta. Un clic en la torre no espera a que termine un modelo.

La simulación de escenarios de esta capa es distinta de la capa 9. Aquí se pregunta «qué pasaría si» sobre una copia. Allá se hace correr una jornada entera por las mismas pantallas.

---

## Capa 9 — Simulación

**Qué hace.** Corre una jornada hospitalaria realista por el mismo programa que usaría el hospital en vivo. Crea una institución de demostración, con sus camas, turnos, estaciones y la meta del 85 %. Emite hechos por la misma entrada de la capa de conexión. Torre, estación, identidad, núcleo, reporte e inteligencia son los de producción. La marca de la institución mantiene esa jornada aparte de cualquier hospital real. Los gemelos reales no se mueven.

La simulación usa la tecnología que el hospital ya tiene, en forma de fuentes:

- Un censo que llega como llegaría una lectura de DB2.
- Movimientos de ingreso y egreso con la cadencia de un AS/400 de admisiones.
- Identificaciones de personal como lecturas RFID en las estaciones del turno.
- Equipos que aparecen en un área como avisos BLE, si la institución de demostración tiene ese canal encendido.
- Hechos etiquetados como Orbital o BMI solo en los tipos ya traducidos al modelo interno, hasta que el canal real de cada uno quede documentado.

Quien mira la página ve el mismo plano, las mismas estaciones y el mismo reporte, con una franja visible: **simulación**. Puede correr en tiempo de reloj, como un turno de verdad, o acelerada, para recorrer un día en minutos durante una capacitación. En los dos ritmos el orden es el de una jornada real: ingresos de la mañana, bloque quirúrgico, limpieza, egresos de la tarde, ocupación oscilando dentro de la banda.

Los datos son sintéticos. Sirven para demostrar el flujo, capacitar y probar conectores antes de apuntarlos al DB2 o al AS/400 reales.

---

## Cómo una capa depende de la otra

La dependencia es de información, no de pantallas acopladas.

```text
Institucion
    │  configuracion vigente (responsabilidades, plano, meta 85 %)
    ├──────────────► Identidad
    ├──────────────► Nucleo          (pasos de estado permitidos)
    ├──────────────► Torre           (plano y banda)
    └──────────────► Inteligencia    (restricciones y meta)

Conexion o Simulacion
    │  hecho externo
    └──────────────► Nucleo          (actor de sistema con permiso acotado)

Torre o Estacion
    │  solicitud de accion
    └──────────────► Identidad
                         │  permiso efectivo
                         └──────► Nucleo
                                      │  evento + estado del gemelo
                                      ├──────► Reporte      (tramo de hecho)
                                      ├──────► Torre        (plano)
                                      ├──────► Estacion     (listas)
                                      └──────► Inteligencia (lectura)
                                                    │  prediccion y recomendacion
                                                    ├──────► Reporte   (anotacion)
                                                    ├──────► Torre     (cola de decision)
                                                    └──────► Estacion  (si el rol la ve)

Decision humana en Torre o Estacion
    └──────────────► otra solicitud de accion, y el ciclo se repite
```

Si la inteligencia está apagada, la torre y las estaciones siguen operando con el núcleo: se ve el estado, se ejecutan las acciones, el reporte crece. La banda del 85 % sigue dibujada con la ocupación real. Faltan el pronóstico y la cola de propuestas.

Si una estación no tiene cámara, la lista se opera con RFID y con el tacto. Identidad y núcleo no cambian.

Si un conector se detiene, el núcleo conserva el último estado válido y la torre muestra la hora del último hecho de esa fuente. El resto de las fuentes sigue entrando.

---

## Flujo de trabajo

Un ingreso, de punta a punta, con la capa que actúa en cada paso.

1. **Conexión o administración.** Llega un ingreso desde el canal de admisiones, o una persona lo registra en la estación. Se abre el episodio.
2. **Núcleo.** Graba `PatientRegistered` y crea el reporte vacío con su primer tramo.
3. **Inteligencia.** Anota probabilidad de hospitalización, estancia estimada y presión sobre la banda del área. Es anotación.
4. **Torre.** Muestra la espera y la recomendación de cama: tipo correcto, área correcta, efecto sobre el 85 %.
5. **Identidad.** La gestora aprueba. El permiso efectivo cubre «asignar cama».
6. **Núcleo.** La cama pasa a reservada. El evento lleva autora, hora y versión del gemelo.
7. **Reporte.** Suma la decisión y el hecho.
8. **Estación del piso.** Enfermería se identifica, confirma la llegada, la cama pasa a ocupada. Otro tramo.
9. **Torre.** El plano pinta esa cama ocupada y recalcula la ocupación gestionada del área y del hospital.
10. Mientras tanto, **inteligencia** sigue en su ritmo. Si el área se acerca al 90 %, deja una propuesta en la cola. El estado no se mueve hasta que alguien con responsabilidad la aprueba.

El cierre es simétrico. El egreso lo declara quien tiene esa responsabilidad o llega por el adaptador del sistema clínico. El núcleo libera la cama hacia limpieza. La estación de aseo la ve en su lista porque identidad filtró «cerrar limpieza» para ese rol y ese piso. Al cerrar la limpieza, la cama vuelve a la oferta. Si en ese momento la ocupación está bajo la banda y hay espera del mismo tipo de cama, la torre propone la asignación. Si no hay espera, la cama queda disponible y la holgura se lee en el instrumento del 85 %.

```mermaid
sequenceDiagram
  participant Persona
  participant Estacion
  participant Identidad
  participant Nucleo
  participant Torre
  participant Reporte
  participant Inteligencia

  Persona->>Estacion: RFID o rostro
  Estacion->>Identidad: quien es
  Identidad-->>Estacion: acciones vigentes y numeradas
  Persona->>Estacion: numero y confirmacion RFID
  Estacion->>Identidad: solicitud de accion
  Identidad->>Nucleo: permiso efectivo
  Nucleo-->>Torre: estado nuevo del gemelo
  Nucleo-->>Reporte: evento para un tramo
  Nucleo-->>Inteligencia: lectura del evento
  Inteligencia-->>Torre: recomendacion, si la banda lo pide
```

---

## Lenguajes que automatizan el proceso

Se usan pocos lenguajes, cada uno con un lugar visible. La automatización del proceso —pasar de un hecho a un estado, a un tramo y a una recomendación— está escrita en Python, para que una regla de negocio se lea al lado del evento que la dispara.

| Lugar | Lenguaje | Para qué está ahí |
| --- | --- | --- |
| Motor: institución, identidad, núcleo, reporte, conexión, simulación | Python 3 y FastAPI | Reglas, eventos, permisos, adaptadores y la API única del programa |
| Contratos entre capas | Pydantic | Cada objeto de la tabla de contratos tiene forma fija y nombre |
| Página web completa | TypeScript y Next.js | Torre, estación, decisión, reporte, administración y la franja de simulación |
| Aviso inmediato a la página | Redis, con el cliente web en TypeScript | La foto del gemelo y el aviso de que cambió |
| Verdad durable | PostgreSQL | Eventos, gemelos reconstruibles, responsabilidades, reportes, versiones de modelos |
| Lectura de lo que ya existe | SQL sobre DB2, y el canal que AS/400 ya ofrezca | La conexión lee. El sistema legado sigue siendo el dueño de su dato |
| Visión en la estación | Python, OpenCV y MediaPipe | Gesto y, si está encendido, rostro. Corre junto a la cámara |
| Banda del 85 % y horarios | Python con OR-Tools | La meta es una restricción del optimizador, fuera del clic |
| Modelos de estimación | Python, scikit-learn o XGBoost | Se reemplaza un modelo sin rehacer la torre ni la estación |

Node.js no entra al motor. Un solo lenguaje de servidor mantiene las reglas en un lugar. TypeScript queda en la página, que es donde la persona pasa el turno.

La página y el motor se entregan juntos, en contenedores, y pueden correr en el centro de datos del hospital. La estación de visión puede ser la misma tablet o un equipo pequeño al lado de la cámara, en la red interna.

---

## Confiabilidad

El programa trata el evento guardado en PostgreSQL como la verdad. La foto de Redis existe para ser rápida. Si Redis se vacía, el núcleo la reconstruye desde los eventos y la torre vuelve a mostrar el mismo hospital.

Cada solicitud lleva un identificador. Llegar dos veces —un doble toque, un reintento del adaptador— produce un solo cambio de estado.

Cada gemelo tiene versión. Dos personas no dejan la misma cama ocupada y libre. La solicitud que llega tarde recibe el estado actual y, si el paso ya no es válido, queda como intento rechazado.

Los adaptadores guardan hasta dónde leyeron, reintentan y dejan el error visible en la página de institución: fuente, hora, motivo. El resto del hospital sigue operando con el último estado válido de esa fuente.

La institución de simulación tiene otro identificador. Sus eventos no se mezclan con los de un hospital real. La franja de simulación permanece en pantalla mientras esa institución está abierta.

Las copias de seguridad cubren PostgreSQL. La recuperación de un gemelo es volver a leer sus eventos. Los permisos se comprueban en Python en cada acción, también cuando la página ya mostró el botón.

Los modelos nuevos esperan aprobación. Una predicción no escribe un estado. Una recomendación aprobada entra como solicitud normal, con autora humana, y el reporte guarda las dos cosas: la propuesta y la decisión.

La información de salud y las plantillas biométricas, si el rostro está encendido, viajan cifradas y se guardan cifradas. El desarrollo y la simulación usan datos sintéticos. El tratamiento sigue la Ley 1581 de 2012 y el régimen de datos sensibles de salud.

---

## Rapidez

El camino que la persona espera —identificarse, ver sus acciones, confirmar, ver el plano cambiar— es corto y local. El camino pesado —modelos, optimización, lectura de un censo legado— va por otro ritmo y no bloquea ese clic.

| Camino | Qué lo hace rápido | Tiempo de referencia en la red del hospital |
| --- | --- | --- |
| Solicitud aceptada y gemelo actualizado | Una escritura del evento y de la versión, sin esperar a la inteligencia | Por debajo de 300 ms en el motor |
| La torre refleja el cambio | Aviso por Redis a la página, que ya tiene el plano armado | Por debajo de 1 s |
| La estación muestra las acciones | Identidad devuelve solo la lista vigente, ya numerada | Por debajo de 1 s tras la identificación |
| El gesto resalta una opción | El cálculo visual ocurre en el dispositivo, sobre la lista ya recibida | Por debajo de 200 ms en la estación |
| Un hecho legado aparece | El adaptador entrega en cuanto el canal responde; la torre muestra la hora de origen | Segundos, o un minuto si la fuente se consulta por lotes |
| Pronóstico y recomendación | Cola propia, cada 5 o 15 minutos y tras cambios de oferta | Fuera del clic. La torre muestra la hora del cálculo |

La página pide al motor el estado ya calculado. No recorre las 180 camas en el navegador para sacar el porcentaje: el núcleo publica la ocupación gestionada del hospital y de cada área junto con la foto.

Cuando DB2 o el AS/400 responden con demora, el plano no se congela. Sigue mostrando el último evento aplicado y la hora de esa fuente, para que el turno distinga «el hospital está así» de «esta fuente todavía no entregó el movimiento de las 10:04».

---

## La página web

La página es el programa, no un folleto al lado del programa. Quien entra a trabajar abre esta web. Está hecha para un turno largo en un hospital: densidad tranquila, números legibles, un plano de verdad y un reporte que se lee como documento.

Se evita el aspecto de plantilla genérica de tablero: no hay una cuadrícula de tarjetas iguales, ni un recuadro de bienvenida, ni una paleta de demostración. Cada superficie tiene una forma propia porque el trabajo es distinto.

**Tipografía.** Public Sans para operar: clara en tablas, en el plano y en los números de ocupación, con cifras tabulares para que el 85 % no salte de ancho. Source Serif 4 para el reporte de la atención y para el nombre del hospital, porque ese relato se lee, no se escanea como un monitor de alarmas.

**Color.** Tinta `#14202B` sobre papel `#F3EEE6` en el reporte, en la decisión y en la administración. La torre de control usa el mismo tinta como fondo de turno, con el papel reservado a la ficha de la cama y al reporte, para que el plano descanse la vista en una jornada de noche. El teal `#1F6F6A` marca disponible. El azul `#243E73` marca ocupada. El cobre `#B8612E` se reserva para lo que espera a una persona: una confirmación, una recomendación, una fuente detenida. El rojo queda para bloqueada o fuera de servicio. La banda del 85 % se dibuja como una escala con el centro marcado, no como un semáforo suelto.

**Cinco superficies.**

| Superficie | Quién la usa | Cómo está compuesta |
| --- | --- | --- |
| Entrada | Cualquier turno | Nombre del hospital, turno, ocupación de ahora frente al 85 %, y una sola acción: identificarse. |
| Torre | Gestión del turno | A la izquierda el plano del piso, cama por cama. A la derecha la escala del 85 %, las alertas con hora y la cola de recomendaciones. Al elegir una cama, la ficha tapa solo el detalle, y el plano sigue visible. |
| Estación | Personal en el punto | Fondo de papel, nombre de la persona en grande, de cuatro a ocho acciones numeradas. Pensada para leerse a un metro y para el gesto. |
| Decisión | Quien aprueba capacidad | Una recomendación a la vez, en formato de nota: qué, por qué, a quién afecta, en qué queda la banda, Aprobar y Rechazar. |
| Reporte | Quien reconstruye la atención | Hora al margen, hechos en tinta, estimaciones en el margen, decisiones con el nombre de quien las tomó. Crece hacia abajo con cada registro. |
| Institución | Administración del programa | Personas, responsabilidades, recursos, estaciones, conectores y la meta de ocupación. Formularios seguidos, con el historial del cambio al lado. |

La torre está pensada para escritorio y para una pantalla de muro. La estación está pensada para tablet en horizontal. El reporte se lee en las dos.

La franja de simulación, cuando la institución abierta es la de demostración, cruza el borde superior en cobre y con la palabra simulación. Las mismas cinco superficies sirven para el hospital real y para la jornada simulada.

---

## Responsabilidades dentro del programa

El catálogo de responsabilidades vive en la capa de institución y se edita en la superficie Institución de la página. Desde ahí se puede:

- Agregar una persona, con identificación institucional, cargo, especialidad, área, turno y métodos de acceso.
- Desactivarla. Deja de ejecutar acciones nuevas. Su nombre permanece en los tramos ya escritos.
- Crear una responsabilidad, editar su descripción y retirarla del catálogo.
- Asignarla o quitarla por persona, por rol, por área, por turno, por tipo de recurso o por vigencia.
- Delegarla a otra persona, con inicio, vencimiento, alcance y motivo, y revocarla en el momento.
- Cambiar qué acción de la estación corresponde a esa responsabilidad, incluido el nivel de criticidad y si pide confirmación RFID.

Identidad arma el permiso efectivo con esa configuración en cada solicitud. Quitar una responsabilidad a media mañana saca la acción de las estaciones en la siguiente identificación y hace que el núcleo rechace una sesión que todavía la mostraba.

Cada cambio guarda quién lo hizo, cuándo, el valor anterior y el nuevo. Esa bitácora es parte del programa, en la misma superficie, y no altera los reportes de atención ya escritos.

---

## Tecnología y recursos que ya están

El programa se apoya en lo que el hospital opera hoy y agrega la página, el núcleo y las estaciones. No pide reemplazar el AS/400, ni DB2, ni los sistemas que la institución conoce como Orbital y BMI, ni las credenciales RFID.

| Ya existe | Cómo lo usa el programa |
| --- | --- |
| Credencial y lectores RFID | Identificación y confirmación en la estación |
| Marcas BLE de equipos, si están en uso | Pista de ubicación del equipo, vía adaptador |
| IBM DB2 | Lectura del censo o de los movimientos que esa base ya contiene |
| AS/400 | Lectura de admisiones y movimientos por el canal que ese equipo ya tenga |
| Orbital y BMI | Adaptador propio, encendido cuando el canal real está documentado |
| Mensajería HL7, si ya la usan | Ingreso, egreso y traslado como hechos de episodio |
| Cámaras en accesos de servicio o puestos, si ya las hay | Solo si se orientan a la estación. El proceso de visión es local |
| Tablets o PCs de puesto | La estación web, a pantalla completa |
| Red y centro de datos del hospital | Motor, PostgreSQL y Redis, sin depender de un proveedor de nube |

Lo que el programa incorpora, porque el hospital no lo tiene como sistema de capacidad, es el núcleo de gemelos, la torre, el reporte vivo, la administración de responsabilidades y la inteligencia de la banda del 85 %.

---

## Una jornada simulada, como en producción

Institución de demostración, sintética, cargada en el programa: **Hospital de demostración**, 180 camas dotadas, 8 quirófanos, meta 85 % (153 camas), banda 148–158. Personal de turno con responsabilidades ya asignadas desde la página. Fuentes de la jornada: censo al estilo DB2, movimientos al estilo AS/400, RFID en estaciones, BLE en equipos del bloque. Orbital y BMI permanecen apagados en esta jornada hasta tener su canal; la página los muestra como conectores disponibles y detenidos a propósito, igual que se vería un conector aún no encendido.

La franja dice simulación. El reloj puede ir en tiempo real. Esta es la misma mañana que vería la torre.

**06:40 — Ocupación gestionada 79 % (142/180).** Por debajo de la banda. La torre lo muestra en la escala, sin alarma. Inteligencia anota ingresos previstos de la mañana y deja la holgura como contexto. No propone cerrar áreas: el bloque quirúrgico de hoy va a empujar el piso de cirugía hacia la banda.

**07:12 — Admisión.** Llega el movimiento de **Ana R. Soto**, paciente sintética, cirugía general. Conexión entrega el hecho. Núcleo abre el episodio `EP-10442`. Reporte, tramo 1. Inteligencia anota estancia estimada de 46 horas. Es anotación, la cama sigue libre.

**07:18 — Asignación.** Recomendación: cama `C-3-214`, tipo y área correctos. Efecto: la ocupación del área sube y el hospital sigue bajo el techo de la banda. **M. León** aprueba en la superficie Decisión. Núcleo reserva la cama. Reporte, decisión y hecho.

**07:41 — Piso 3.** **J. Ramírez**, enfermería, RFID en la estación. Confirma la llegada. La cama pasa a ocupada. Torre: 143 ocupadas. El plano pinta `C-3-214`.

**09:05 — Quirófano 2.** **Dra. Pérez** se identifica. La cámara de la estación, si está encendida, propone su identidad; la credencial RFID la confirma al iniciar. Gesto o toque sobre el número de su cirugía. Confirmación RFID. Núcleo: quirófano en cirugía, médica en cirugía. Reporte, tramo con dispositivo. Torre mueve la sala.

**10:52 — Fin de cirugía.** La doctora cierra. El quirófano pasa a limpieza. Inteligencia publica ventana de aseo de 25 minutos y próxima disponibilidad estimada a las 11:17. La torre muestra esa hora como estimación.

**10:58 — Limpieza.** **C. Díaz** ve la sala en su lista, porque su responsabilidad es de ese bloque. Inicia y, a las 11:16, cierra. Hechos en el núcleo y tramos en el historial del quirófano.

**11:30 — Ocupación 84 % (151/180).** Dentro de la banda. La escala de la torre queda en la zona de confort. Hay espera corta en medicina interna. Inteligencia propone adelantar dos limpiezas ya pendientes de ese piso, no mover a la paciente del quirófano. Gestión aprueba las limpiezas. Las estaciones de aseo de ese piso reciben las salas en su lista.

**14:10 — Ocupación 87 % (157/180).** Borde alto de la banda. Pronóstico a cuatro horas: 91 % si los egresos de la tarde se retrasan. Recomendación: no abrir todavía la contingencia; priorizar el alta operativa ya declarada por el sistema de origen y la limpieza de seis camas de medicina. La gestora aprueba el orden de limpieza. El programa no declara ningún egreso por su cuenta.

**15:05 — Egreso en medicina.** Llega el hecho de egreso. Seis camas pasan a pendiente de limpieza a lo largo de la hora. Las estaciones de aseo las van cerrando. A las 16:40 la ocupación vuelve a **85 % (153/180)**.

**18:40 — Estancia de Ana R. Soto.** Inteligencia escribe una segunda anotación: 22 horas restantes. La primera anotación de las 07:14 sigue en el reporte. La cama no se mueve.

**Día siguiente, 15:10 — Egreso.** Personal autorizado registra el egreso. La cama `C-3-214` queda pendiente de limpieza. El reporte del episodio se cierra como versión de lectura: apertura, reserva, ocupación, cirugía, egreso, y al lado las dos estimaciones. La limpieza sigue en el gemelo de la cama, ya fuera del episodio.

Durante toda la jornada la ocupación cruzó 79 %, 84 %, 87 % y 85 %. La banda se sostuvo con asignación por tipo de cama, orden de limpieza y lectura temprana del 91 % previsto. Cada paso tuvo autor, quedó en un gemelo y alargó un reporte. Las pantallas fueron las de producción, sobre la institución de demostración.

Cuando el hospital real encienda el adaptador de DB2 o de AS/400, la torre no cambia de forma. Cambia la fuente del hecho: de la simulación al canal real, con la hora de origen a la vista y el conector en estado activo.

---

## Qué queda fijo de la idea operativa

Este diseño técnico conserva lo que `DOCUMENTATION.md` ya fijó.

- Cada recurso tiene un gemelo y cada cambio es un evento.
- La torre, la estación y el reporte muestran el mismo estado.
- La persona se identifica y actúa dentro de responsabilidades editables en el programa.
- La inteligencia recomienda. Una persona aprueba. El núcleo graba.
- La simulación de escenarios no toca la operación real. La jornada de la capa 9 corre en una institución aparte, por el mismo programa.
- Un hospital nuevo se carga en la capa de institución: camas, roles, responsabilidades, meta de ocupación y conectores.

La capacidad se gestiona alrededor del 85 % para dejar al paciente en una cama adecuada, con el aseo hecho y con personal en carga sostenible, y para dejar al hospital un margen real antes de la saturación.
