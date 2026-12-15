# Medihelp Capacity Intelligence

## Idea de los tres sistemas

Este documento describe la idea operativa de la plataforma. No es un manual de instalación ni un diseño de código. Parte de una sola premisa: el hospital ya tiene sistemas, personas y rutinas. Medihelp no los reemplaza. Los observa, los representa y los conecta para que cada recurso tenga un estado confiable, cada acción deje rastro y cada decisión operativa llegue con contexto.

La plataforma se organiza en tres sistemas independientes, unidos por un núcleo común:

1. **Control operativo en tiempo real.** El centro desde el que se ve y se administra el hospital mientras ocurre.
2. **Identidad y flujo en el punto de atención.** El lugar donde la persona se identifica y ejecuta solo lo que su rol le permite.
3. **Inteligencia predictiva y prescriptiva.** El sistema que anticipa saturación, estancia y demanda, y propone acciones que una persona autorizada aprueba.

Debajo de los tres vive el **núcleo de gemelos digitales**. Cada cama, habitación, quirófano, equipo y trabajador tiene una representación digital con estado, ubicación, restricciones e historial. Ese estado no se edita a mano como si fuera una celda suelta: se reconstruye a partir de eventos. Un evento es un hecho con hora, autor, recurso, estado anterior y estado nuevo.

El hilo que recorre los tres sistemas es el **reporte vivo de la atención**. Cada registro —un ingreso, una cama asignada, el inicio de una cirugía, el cierre de una limpieza— agrega un tramo a ese reporte. El reporte no se redacta al final del día. Crece con la atención.

Concepto de funcionamiento:

**Observar → Integrar → Representar → Predecir → Optimizar → Decidir.**

La decisión operativa importante permanece en una persona autorizada. La plataforma recomienda, registra y actualiza el estado. No asigna tratamientos, no modifica diagnósticos y no toma decisiones clínicas por su cuenta.

---

## El problema que resuelve

En un hospital, la capacidad no es un número de camas. Es el estado real de cada cama, de cada quirófano, del personal que puede atender ahora y del tiempo que falta para que un recurso vuelva a estar libre. Ese estado hoy suele estar repartido entre sistemas antiguos, planillas, radios y la memoria de quien está de turno.

Eso produce cuatro fallas concretas:

- Una cama figura libre en un sistema y ocupada en otro.
- La limpieza, el alta y la siguiente admisión no se encadenan: hay espera aunque el recurso ya terminó su ciclo.
- Quien opera en el piso no tiene una interfaz acorde a su rol. El médico, la enfermería, limpieza y mantenimiento comparten pantallas que muestran de más o de menos.
- Las decisiones de cupo se toman mirando el presente, sin una estimación de las próximas horas ni una comparación de alternativas.

Medihelp trata la capacidad como un proceso continuo. Cada cambio del hospital produce un evento. El evento actualiza el gemelo del recurso. El control en tiempo real lo muestra. La persona en el punto de atención lo ejecuta. La inteligencia lo usa para anticipar y recomendar. El reporte de la atención lo conserva.

Usuarios principales:

| Quién | Qué hace en la plataforma |
| --- | --- |
| Gestión hospitalaria | Lee ocupación, alertas y recomendaciones, y aprueba decisiones de capacidad. |
| Administración de ingresos | Registra pacientes, consulta disponibilidad y gestiona asignaciones dentro de su permiso. |
| Médicos y anestesiólogos | Confirman cirugías y atenciones asignadas, e inician o cierran su participación. |
| Enfermería | Confirma atención y actualiza los estados operativos que su rol permite. |
| Limpieza | Toma habitaciones pendientes, inicia y cierra limpieza, reporta novedades. |
| Mantenimiento | Atiende equipos y camas reportados, y devuelve el recurso a disponibilidad tras validación. |
| Analistas | Revisan modelos, error entre predicción y realidad, y escenarios simulados. |
| Administradores de la plataforma | Configuran áreas, roles, permisos, dispositivos y conectores del hospital. |

---

## Base compartida: el gemelo y el evento

Los tres sistemas leen y escriben la misma representación del hospital. Por eso pueden desplegarse por separado y seguir mostrando el mismo estado.

### Qué es un gemelo

Un gemelo es la ficha viva de un recurso. Si el hospital tiene 200 camas, existen 200 gemelos de cama, cada uno ligado a su habitación y a su área. Lo mismo aplica a quirófanos, equipos y personas en turno. Cada paciente tiene también un gemelo digital, con su estado, su cama y el historial de tratamientos, procedimientos y eventos. La historia clínica de ese gemelo se puede descargar en PDF. El flujo de estación, gestos y simulación está en [estacion-gestos-gemelo.md](estacion-gestos-gemelo.md).

Cada gemelo guarda:

- Identificador único y tipo de recurso.
- Ubicación.
- Estado actual y disponibilidad.
- Responsable, cuando corresponde.
- Restricciones operativas y datos de mantenimiento.
- Historial de cambios y eventos asociados.
- Fecha de la última actualización.

Los estados son configurables por hospital. La base de camas incluye: disponible, ocupada, reservada, pendiente de limpieza, en limpieza, en mantenimiento, bloqueada y pendiente de asignación. La de quirófanos incluye: disponible, programado, en preparación, en cirugía, en recuperación, en limpieza, en mantenimiento y fuera de servicio. La de personal incluye: disponible, asignado, en atención, en cirugía, en descanso, fuera de turno y no disponible.

### Qué es un evento

Cada modificación produce un evento. Ejemplos: paciente registrado, paciente admitido, cama asignada, cama ocupada, cama liberada, limpieza iniciada, limpieza terminada, mantenimiento iniciado o terminado, cirugía programada, iniciada o terminada, personal que ingresa, se asigna o sale, equipo asignado.

Cada evento guarda identificador, tipo, fecha y hora, recurso, quién o qué sistema lo originó, estado anterior, estado nuevo, fuente e información complementaria. El mismo evento, recibido dos veces, no cambia el estado dos veces. Dos personas no pueden dejar una cama ocupada y disponible a la vez. Si una operación debe corregirse, se registra un evento compensatorio: el historial muestra el hecho y la corrección.

El estado actual de cualquier gemelo puede reconstruirse leyendo su historial. Esa misma lectura es la materia del reporte de la atención.

### De dónde llega la información

El hospital conserva sus sistemas. Medihelp se conecta por adaptadores independientes: RFID, BLE, AS/400, DB2, APIs, HL7, FHIR, archivos, webhooks y los sistemas institucionales que existan, entre ellos los que el hospital ya nombra como Orbital o BMI. Cada adaptador traduce lo externo al modelo interno. El núcleo no queda atado a un fabricante.

El modelo interno distingue paciente, episodio de atención, recurso, personal, ubicación, evento, asignación, disponibilidad, predicción y recomendación. Cada dato tiene un sistema responsable. Una actualización externa no pisa un dato crítico sin reglas de validación y de conflicto.

---

## Sistema 1 — Control operativo en tiempo real

### Para qué existe

Es el centro de control del turno. Muestra el hospital con la menor latencia que permita la integración y permite a quien tiene permiso actuar sobre los recursos: asignar, liberar, cambiar estado, registrar mantenimiento, consultar historial.

No es un tablero de totales. El total de camas libres es la consecuencia de 200 gemelos. La unidad de trabajo es el recurso individual.

### Qué se ve al entrar

Indicadores del momento:

- Camas: total, disponibles, ocupadas, reservadas, en limpieza, en mantenimiento y porcentaje de ocupación.
- Quirófanos: disponibles, ocupados y cirugías programadas.
- Personal: disponible, asignado y fuera de servicio.
- Equipos médicos disponibles.
- Alertas operativas y cambios recientes.

Una alerta nace de un hecho, no de un color decorativo. Ejemplos: una cama lleva más tiempo del previsto en limpieza, un quirófano terminó cirugía y sigue sin pasar a limpieza, un área se acerca al umbral de saturación que el hospital configuró, una predicción de egreso ya venció y la cama sigue ocupada.

### Vista de camas y habitaciones

Cada cama es una unidad en el mapa del piso. Al seleccionarla se ve identificador, habitación, área, estado, paciente asociado según permiso, hora de ocupación, tiempo de estancia, personal responsable, historial, limpieza, mantenimiento y, cuando el tercer sistema ya calculó algo, la disponibilidad estimada.

Se filtra por piso, área, habitación, estado, tipo de cama, disponibilidad y mantenimiento. Quien gestiona cupos responde en segundos: dónde hay una cama de este tipo, cuál está a punto de liberarse, cuál está bloqueada y por qué.

### Vista de quirófanos

Cada quirófano muestra cirugía programada o en curso, horario, personal asignado, equipamiento, tiempo estimado de finalización, tiempo de limpieza posterior y disponibilidad estimada. El control ve el bloque quirúrgico como una secuencia, no como una lista de nombres.

### Personal y acciones de gestión

La vista de personal muestra identidad, rol, especialidad, turno, ubicación cuando la política del hospital y el mecanismo de seguimiento lo autorizan, asignaciones, disponibilidad y actividad en curso. La ubicación no se infiere. Existe solo si el hospital activó un medio permitido.

Quien tiene permiso puede crear o modificar recursos, asignar y liberar camas, cambiar estados, registrar mantenimiento, administrar turnos y consultar indicadores. Toda acción queda en el historial del gemelo y en el reporte del episodio que toque.

### Cómo se automatiza dentro de este sistema

El tablero no espera a que alguien actualice una planilla. Cuando llega un evento válido, el gemelo cambia y la pantalla de quien está mirando ese recurso cambia con él.

Encadenamientos operativos que el hospital puede activar como reglas, siempre dentro de los estados que configuró:

- Cama liberada por egreso → pasa a pendiente de limpieza y entra a la cola del personal de aseo del área.
- Limpieza terminada, si el hospital exige inspección → pasa a pendiente de inspección. Si no la exige → pasa a disponible.
- Mantenimiento iniciado → la cama o el equipo sale de la oferta de asignación. Mantenimiento cerrado y validado → vuelve según la regla del área.
- Cirugía iniciada → el quirófano pasa a en cirugía y el personal asignado pasa a en cirugía. Cirugía terminada → el quirófano pasa a limpieza o recuperación según el flujo configurado, y se calcula la próxima ventana libre.
- Una acción contradictoria (ocupar una cama que ya está en mantenimiento) se rechaza y queda registrada como intento, no como cambio de estado.

Estas reglas mueven estados operativos. No deciden el alta clínica ni el tratamiento. El alta la registra una persona autorizada o el sistema clínico responsable, a través del adaptador. Medihelp recibe ese hecho y dispara el ciclo del recurso.

### Qué hace la persona en este sistema

La persona de gestión lee, filtra, asigna y corrige. Confirma las operaciones críticas. Si el tercer sistema sugiere una cama, aquí se ve la sugerencia con su motivo, y la asignación ocurre cuando alguien con permiso la acepta. El tablero refleja la decisión; no la ejecuta en silencio.

---

## Sistema 2 — Identidad y flujo en el punto de atención

### Para qué existe

Es la capa humana de la operación. Vive en tablets, kioscos o pantallas en los puntos donde el trabajo realmente ocurre: acceso a quirófano, puesto de enfermería, control de limpieza, mantenimiento. Reconoce al trabajador, verifica permisos en el servidor y muestra únicamente las acciones que esa persona puede ejecutar en ese momento.

Identificarse no autoriza. Cada acción vuelve a comprobar permiso, contexto y estado del recurso.

### Cómo se identifica la persona

El hospital elige uno o varios métodos: RFID, credencial institucional, código QR, usuario y contraseña, autenticación de más de un factor. El reconocimiento facial es opcional. Si se usa, exige consentimiento cuando corresponda, almacenamiento protegido y una alternativa que no sea biométrica. Nadie queda fuera de la plataforma por no usar la cara.

Para confirmar una acción, el personal puede usar el recurso RFID u otro medio táctil o físico. El gesto de la mano, descrito más abajo, es un modo adicional de selección, nunca el único.

### Lo que ve cada rol

Tras identificarse, la pantalla muestra nombre, rol y la lista de acciones de esa sesión. Los roles y los permisos se configuran por hospital. No se asume que dos personas del mismo oficio tengan los mismos permisos. Un permiso puede depender del cargo, la especialidad, el área, el turno, el recurso, la operación, la vigencia o una asignación concreta.

Referencia de acciones, siempre filtrada por el permiso real:

- **Médico:** pacientes asignados, inicio y fin de atención, inicio y fin de cirugía, disponibilidad de quirófanos, asignaciones.
- **Anestesiólogo:** cirugías asignadas, confirmación de disponibilidad, inicio y fin de su participación.
- **Enfermería:** confirmación de atención, actividades autorizadas, pacientes asignados, estados operativos permitidos.
- **Limpieza:** habitaciones pendientes, inicio y fin de limpieza, novedades, habitación pendiente de inspección.
- **Mantenimiento:** equipos y camas reportados, inicio y fin de mantenimiento, novedades, solicitud de validación de disponibilidad.
- **Administración:** registro de pacientes, disponibilidad, ingresos, egresos y asignaciones según permiso.

Restricciones que el servidor aplica, no solo la pantalla: enfermería no inicia una cirugía; un médico sin autorización vigente no inicia una cirugía; un médico autorizado la inicia si está asignado y el quirófano cumple las condiciones; limpieza solo toca limpieza y disponibilidad operativa; mantenimiento no registra altas clínicas; administrar permisos no otorga privilegios clínicos.

### Flujo de una acción

1. La persona llega a la estación.
2. El sistema identifica su identidad.
3. El servidor verifica credenciales y permisos efectivos, incluidas delegaciones vigentes.
4. La pantalla muestra nombre, rol y acciones disponibles, cada una con un número de sesión.
5. La persona elige la acción.
6. El sistema pide solo los datos que esa acción necesita.
7. Se valida de nuevo permiso, asignación y estado del recurso.
8. Si la operación es crítica, pide confirmación. La confirmación puede hacerse con RFID.
9. Se registra el evento.
10. Los gemelos afectados cambian de estado.
11. El control en tiempo real muestra el cambio.
12. El reporte de la atención suma un tramo.

Claramente, si el llega a una habitacion diferente a la que fue asignada se le notifica y se hace el ajuste. Cada detector de identidad esta en la sala o habitacion donde se hara el procedimiento, para tratamientos y procedimientos mas delicados como administracion de medicamnetos o cirugia debe autenticarse con el rostro y el RFID, y tal vez con otro sistema de seguridad.

Ejemplo. La doctora Pérez se identifica en la estación del área quirúrgica. El sistema comprueba que puede operar y le muestra sus cirugías programadas. Elige una y registra el inicio. En ese momento el sistema registra a la médica y la cirugía, pasa el quirófano a en cirugía, pasa su disponibilidad a en cirugía, actualiza los recursos ligados, envía el evento al núcleo, refresca el control y escribe el tramo en el reporte del episodio.

### Delegación

Una persona puede delegar una función que ella misma posee, de forma temporal o permanente, con delegante, delegado, permiso, alcance, área, recursos, inicio, vencimiento, justificación y estado. La delegación no amplía las facultades del delegante ni cruza restricciones profesionales o legales. Se revoca de inmediato y queda auditada. Un permiso vencido deja de aparecer en la lista y el servidor lo rechaza aunque la pantalla de una sesión vieja todavía lo mostrara.

### Selección por gesto

En estaciones donde el contacto con la pantalla es inconveniente, la persona puede elegir la acción con la mano: el sistema asocia un número a cada acción permitida, la cámara interpreta el número, resalta la opción y pide confirmación antes de ejecutar. La interpretación se ajusta a luz y posición, y se evalúa con modelos de visión y seguimiento de la mano.

Un gesto incorrecto no ejecuta nada. Un gesto nunca reemplaza la autorización del servidor. Siempre existe el camino táctil, físico o manual, y la confirmación por RFID.

### Qué automatiza y qué deja en la persona

Automatiza la construcción de la pantalla, la comprobación de permisos, el rechazo de acciones fuera de contexto y la escritura del evento con autor, hora, dispositivo, recurso y resultado. La persona aporta el juicio: inicia la atención, confirma que la limpieza quedó bien, reporta una novedad, acepta o no una reasignación. Las operaciones críticas piden confirmación. Si algo se registró mal, se corrige con un evento compensatorio, no borrando el rastro.

Cada estación anota en el evento desde qué dispositivo se hizo. Eso permite reconstruir no solo qué pasó, sino dónde se declaró.

---

## Sistema 3 — Anticipar y recomendar

### Para qué existe

Usa el historial y el estado vivo del núcleo para estimar qué va a pasar con la capacidad y para proponer decisiones operativas. Está separado de los otros dos: puede actualizarse o reemplazarse sin rehacer el control ni las estaciones. Consume eventos y gemelos. No escribe estados reales por su cuenta.

Sus salidas son de dos clases: **predicciones**, que estiman, y **recomendaciones**, que proponen. Ninguna de las dos mueve una cama, un quirófano o un turno hasta que una persona autorizada la aprueba. Esa aprobación, si ocurre, entra al hospital como un evento normal del sistema 1 o del sistema 2, con autor humano.

### Qué predice

Los modelos son intercambiables. El hospital activa los que su información alcanza a sostener.

- **Hospitalización:** probabilidad de requerir cama, demanda futura, ingresos esperados y distribución por área.
- **Estancia:** duración estimada, fecha probable de egreso, tiempo restante y probabilidad de que la estancia se prolongue.
- **Ocupación:** próximas horas, próximos días, camas que quedarán libres y riesgo de saturación.
- **Cirugía:** duración estimada, retrasos probables, demanda de quirófanos, disponibilidad futura y necesidad de recuperación.
- **Personal:** demanda por turno, necesidad de especialistas, riesgo de sobrecarga y huecos de cobertura.
- **Recursos:** necesidad de equipos, riesgo de indisponibilidad y mantenimiento probable.

Cada predicción queda guardada con su hora, su versión de modelo y el valor que después tuvo la realidad. Esa comparación es la que permite ver si el modelo sigue siendo útil.

### Qué recomienda

Las recomendaciones salen de la predicción y de las restricciones del hospital: competencias, descansos, tipos de cama, tiempos de preparación y de limpieza.

- **Camas:** a qué cama asignar, cuáles se liberan pronto, qué limpiezas conviene adelantar, dónde está el cuello de botella, cómo bajar la espera.
- **Quirófanos:** distribución de cirugías, choques de horario, ventanas reales descontando preparación y limpieza.
- **Personal:** distribución de turnos, cobertura faltante, sobrecarga y reasignaciones que respetan competencia, descanso y norma laboral.
- **Capacidad general:** escenarios comparados, recursos críticos y tiempos muertos.

Toda recomendación muestra acción propuesta, motivo, recursos, beneficio esperado, riesgos o restricciones, nivel de confianza e impacto estimado. Es explicable y auditable. Quien la aprueba ve por qué se propone. Quien la rechaza deja el rechazo registrado, y ese rechazo también informa el seguimiento del modelo.

### Simulación

Antes de cambiar la operación real se puede preguntar, sobre una copia del estado: qué pasa si la demanda de hospitalización sube 20 %, si dos quirófanos entran a mantenimiento, si las cirugías se alargan, si falta enfermería o si se retrasan ciertas altas. El sistema compara escenario actual, escenario simulado y escenario optimizado. La simulación no toca los gemelos reales ni el reporte de la atención. Si después el hospital adopta una medida, esa medida entra como decisión humana y recién entonces genera eventos.

### Aprendizaje con persona en el medio

El sistema registra predicciones, las compara con el resultado, sigue el error, detecta cuando los datos cambian de comportamiento y cuando el modelo empeora, versiona cada modelo y alerta sobre su rendimiento. Un modelo nuevo no pasa a producción solo. Entra tras validación y aprobación explícita.

La capa humana aquí es una compuerta, no un comentario al margen. El sistema propone. La persona autorizada dispone. La disposición queda en el reporte como decisión, separada de la predicción que la motivó.

---

## Cómo se automatizan los procesos

La automatización recorre el ciclo del recurso y el ciclo de la atención. La persona interviene en los puntos donde hay juicio, permiso o riesgo.

| Proceso | Lo que hace la plataforma | Lo que hace la persona |
| --- | --- | --- |
| Reflejo del estado | Aplica el evento al gemelo y lo publica al control y a las estaciones. | Declara el hecho desde su rol o lo trae el sistema origen vía adaptador. |
| Ciclo de la cama | Encadena liberación, limpieza, inspección si aplica, y disponibilidad. | Confirma el alta operativa que le corresponde, cierra la limpieza, reporta si la habitación no quedó apta. |
| Ciclo quirúrgico | Al inicio y al fin válidos, actualiza quirófano, participantes y ventana de limpieza. | Inicia y cierra la cirugía o su participación. Confirma si el cierre es crítico. |
| Oferta de acciones | Arma la lista según permisos efectivos, turno, área y estado del recurso. | Elige la acción y la confirma. |
| Cupo | Calcula ocupación, camas próximas a liberarse y riesgo de saturación. | Acepta o rechaza la asignación recomendada. |
| Turnos y carga | Detecta huecos y sobrecarga dentro de las reglas laborales configuradas. | Aprueba reasignaciones y delegaciones. |
| Corrección | Impide estados imposibles y registra el intento fallido. | Emite el evento compensatorio cuando el hecho se declaró mal. |
| Integración | Reintenta, marca duplicados, registra el error del conector y no pisa datos críticos sin regla. | El responsable de la integración revisa conflictos que la regla no puede resolver. |
| Modelos | Mide error y deriva de los datos, y deja la nueva versión en espera. | Aprueba el paso a producción. |

Nada de esto depende de que los tres sistemas estén desplegados el mismo día. Con el núcleo y el control ya se ve el estado. Con las estaciones, el personal ejecuta sin pasar por el escritorio de gestión. Con el tercer sistema, la misma operación gana pronóstico y recomendación. El evento es el contrato entre los tres.

---

## Capa humana

La capa humana no es una pantalla de ayuda. Es la regla de que el hospital sigue siendo operado por personas identificadas, con permisos vigentes y con responsabilidad sobre lo que confirman.

Se aplica en cuatro momentos:

1. **Identidad.** Se sabe quién actúa. Los métodos sobran a propósito: RFID, credencial, QR, clave, segundo factor y, solo si el hospital lo habilita, rostro. Siempre hay un camino sin biometría.
2. **Autorización.** El servidor vuelve a mirar rol, contexto, delegación y estado del recurso en el instante de ejecutar. La lista de la pantalla es una ayuda. La decisión de permitirla está en el backend.
3. **Confirmación.** Las operaciones críticas —iniciar cirugía, liberar una cama, cerrar un mantenimiento que devuelve el recurso a la oferta— piden un segundo gesto explícito. RFID sirve para ese cierre.
4. **Aprobación de inteligencia.** Predicciones y recomendaciones se muestran con motivo, confianza e impacto. Mueven la operación solo después de un sí de alguien con permiso. El no también queda escrito.

La delegación, la revocación inmediata y el vencimiento de permisos forman parte de la misma capa. Una persona desactivada no ejecuta acciones nuevas. Su historial permanece.

La plataforma registra quién hizo qué, cuándo, desde qué dispositivo, sobre qué recurso y con qué resultado. Ese registro es la base del reporte y de la auditoría. Cumple el mínimo privilegio, el cifrado en tránsito y en reposo, la separación por institución y la normativa colombiana de datos personales, incluida la Ley 1581 de 2012 y el régimen de datos sensibles de salud. El desarrollo usa datos sintéticos o anonimizados.

---

## El reporte de la atención que evoluciona con cada registro

### Qué es

El reporte de la atención es la narración operativa de un episodio. Nace con el primer registro del episodio y sigue abierto mientras la atención sigue. No se redacta al cierre. Cada evento válido relacionado con ese episodio agrega un tramo, en orden, sin reescribir los anteriores.

Un episodio de atención es la unidad: una persona, un ingreso, los recursos que ocupó, las personas que intervinieron y los estados por los que pasó hasta el egreso. El mismo mecanismo puede leerse al revés, por recurso: la historia de una cama o de un quirófano durante un turno es la secuencia de tramos de los episodios que lo tocaron.

El reporte distingue tres clases de contenido, y las mantiene separadas:

- **Hechos.** Lo que ocurrió: asignación, inicio, cierre, limpieza, mantenimiento. Tienen autor, hora y cambio de estado.
- **Anotaciones de inteligencia.** Predicciones y recomendaciones asociadas al episodio. Informan. No se presentan como hechos.
- **Decisiones humanas.** La aprobación o el rechazo de una recomendación, y las confirmaciones de operaciones críticas. Tienen autor y quedan ligadas a la recomendación que las motivó.

Una corrección no edita el tramo viejo. Agrega un tramo compensatorio. Quien lee el reporte ve el error y la corrección.

### Cuándo suma un tramo

Cada uno de estos registros, venga de una estación, del control o de un adaptador, alarga el reporte:

- Registro del paciente y apertura del episodio.
- Ingreso, asignación de cama, ocupación y liberación.
- Inicio y fin de atención, con la persona que la declara.
- Programación, inicio y fin de cirugía, y la participación de cada profesional.
- Inicio y fin de limpieza, inspección y novedades.
- Inicio, fin y validación de mantenimiento de un recurso del episodio.
- Entrada, asignación y salida del personal ligado al episodio.
- Predicción de estancia o de egreso calculada para ese episodio, marcada como estimación.
- Recomendación de reasignación o de prioridad de limpieza, marcada como propuesta.
- Aprobación o rechazo de esa propuesta.
- Egreso, que cierra el episodio y fija una versión de lectura, sin borrar el historial.

Al cerrarse, el reporte queda consultable como la historia completa de esa atención: duración real, recursos usados, personas que intervinieron, esperas entre un estado y el siguiente, y la distancia entre lo que se predijo y lo que pasó. Esa distancia alimenta el seguimiento del tercer sistema. El reporte del episodio no se usa para reentrenar un modelo en producción sin la aprobación descrita arriba.

### Cómo se lee en cualquier momento

En cualquier instante el reporte tiene un presente y un pasado. El presente es el estado actual de los gemelos del episodio: dónde está la persona, en qué estado está la cama, quién figura a cargo. El pasado es la lista de tramos. El control en tiempo real muestra el presente. El reporte muestra cómo se llegó ahí.

Cada tramo tiene la misma forma:

- Hora.
- Autor: persona identificada o sistema de origen.
- Acción.
- Recurso.
- Estado anterior y estado nuevo.
- Fuente: estación, control, adaptador o motor de inteligencia.
- Resultado: aplicado, rechazado o pendiente de confirmación.

### Ejemplo con datos sintéticos

Episodio de demostración. Paciente sintético **Ana R. Soto**, ingreso por el servicio de cirugía general. Los nombres y los identificadores son ficticios.

**Tramo 1 — 07:12 — Administración — estación de admisiones.**  
Paciente registrada. Se abre el episodio `EP-10442`. Hecho. El reporte existe a partir de aquí: identidad del episodio, hora de apertura y quién lo abrió. Todavía no hay cama.

**Tramo 2 — 07:14 — Motor de inteligencia.**  
Anotación: probabilidad de hospitalización alta para el perfil sintético de ingreso; estancia estimada 46 horas; egreso probable el día siguiente en la tarde. Confianza media. No cambia ninguna cama.

**Tramo 3 — 07:18 — Gestión de camas — control en tiempo real.**  
Recomendación visible: cama `C-3-214`, habitación 214, área de cirugía, por tipo de cama y por un egreso estimado en el pasillo vecino que no compite con esta asignación. La gestora **M. León** aprueba. Decisión humana.  
Hecho siguiente, mismo minuto: cama `C-3-214` pasa de disponible a reservada. Autora: M. León. Fuente: control.

**Tramo 4 — 07:41 — Enfermería — estación del piso 3.**  
**J. Ramírez** confirma la llegada y el inicio de atención. La cama pasa de reservada a ocupada. El personal responsable del gemelo queda actualizado. Hecho.

**Tramo 5 — 09:05 — Quirófano 2 — estación quirúrgica.**  
**Dra. Pérez** se identifica, elige la cirugía programada y confirma el inicio con RFID. El quirófano pasa de programado a en cirugía. La doctora pasa a en cirugía. Hecho, con dispositivo y confirmación.

**Tramo 6 — 10:52 — Misma estación.**  
La doctora registra el fin. El quirófano pasa a en limpieza. Su disponibilidad vuelve a asignada, pendiente del cierre de su participación según el rol. Hecho.  
Anotación automática del control: ventana de limpieza configurada en 25 minutos; próxima disponibilidad estimada del quirófano a las 11:17. Es una estimación operativa, no un hecho consumado.

**Tramo 7 — 10:58 — Limpieza — estación del bloque.**  
**C. Díaz** ve la sala en su lista de pendientes, inicia la limpieza del quirófano. Hecho: en limpieza. A las 11:16 la cierra. Si el hospital pide inspección, el estado queda pendiente de inspección hasta que alguien con ese permiso la marque. Hecho.

**Tramo 8 — 18:40 — Motor de inteligencia.**  
Anotación nueva, que no borra la de las 07:14: con lo ocurrido en el día, el tiempo restante de estancia se estima en 22 horas. La predicción anterior permanece en el reporte para poder compararla.

**Tramo 9 — día siguiente, 15:10 — Administración.**  
Egreso registrado por la persona autorizada. La cama pasa a pendiente de limpieza. Decisión y hecho.  
El reporte del episodio se cierra como versión de lectura: apertura 07:12, ocupación 07:41, cirugía 09:05–10:52, egreso 15:10 del día siguiente. La estancia real queda al lado de las dos estimaciones. La cama sigue su propio ciclo de limpieza en el gemelo, ya fuera de este episodio, y ese ciclo abre tramos en el historial del recurso.

Quien abra el reporte a las 07:20 del primer día ve cuatro tramos y una cama reservada. Quien lo abra después del egreso ve la atención completa. No hubo un documento distinto en cada momento. Hubo el mismo reporte, más largo.

### Qué permite este reporte

- Reconstruir la atención sin depender de la memoria del turno.
- Medir esperas reales entre estados: de reservada a ocupada, de fin de cirugía a quirófano disponible, de egreso a cama limpia.
- Explicar una decisión de cupo: qué se recomendó, quién aprobó, qué pasó después.
- Comparar predicción y realidad sin mezclarlas.
- Auditar un permiso: la acción muestra a la persona, el dispositivo y el resultado, incluido el rechazo.

El reporte es operativo. Describe el curso de la atención y de los recursos. No es una nota clínica, no contiene un diagnóstico producido por la plataforma y no sustituye la historia clínica del sistema que el hospital ya usa para eso. Si ese sistema envía un hecho relevante por el adaptador —un ingreso o un egreso—, el hecho entra como tramo, con la fuente identificada.

---

## Los tres sistemas en un solo movimiento

```text
Estación o sistema externo
        │  declara un hecho (persona identificada o adaptador)
        ▼
Núcleo: valida permiso y contexto, graba el evento, actualiza el gemelo
        │
        ├──► Sistema 1  Control en tiempo real     muestra el estado y las alertas
        ├──► Sistema 2  Otras estaciones           refrescan las listas de quien tiene permiso
        ├──► Sistema 3  Predicción y recomendación calculan y proponen, sin tocar el estado
        └──► Reporte de la atención                agrega el tramo del episodio

Si el sistema 3 propone y una persona aprueba en el sistema 1 o 2,
esa aprobación nace como un evento nuevo y recorre el mismo camino.
```

Una institución nueva se incorpora configurando camas, habitaciones, áreas, quirófanos, roles, permisos, estados, dispositivos, conectores, reglas de asignación, indicadores y los modelos que desea usar. Esos datos no van escritos dentro de la lógica de los tres sistemas. Por eso un hospital adicional no obliga a reconstruirlos.

El desarrollo avanza por fases: primero el núcleo con datos sintéticos, después el control, después las estaciones, después los conectores disponibles y después la inteligencia. Cada fase deja la plataforma ejecutable. Los tres sistemas se despliegan y se escalan por separado, apoyados en la misma fuente operacional.

---

## Límite de la plataforma

Medihelp administra capacidad y operación: recursos, estados, identidad, permisos, predicción y recomendación. Las decisiones clínicas permanecen en el personal autorizado y en los sistemas clínicos responsables. La plataforma las recibe como hechos, cuando existe una integración, y las convierte en estado operativo y en tramos del reporte.

El éxito de la idea se reconoce en doce resultados observables: cada recurso tiene gemelo; los eventos cambian su estado; el control lo refleja; el personal ejecuta solo lo permitido; todo queda auditado; los sistemas externos entran por adaptadores; la plataforma no depende de un solo fabricante; los modelos estiman necesidades; los algoritmos proponen asignaciones; las simulaciones no tocan la operación real; los módulos se despliegan por separado; y un hospital nuevo se configura sin reconstruir los tres sistemas.
