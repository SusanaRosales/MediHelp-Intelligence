# PROMPT MAESTRO — MEDIHELP CAPACITY INTELLIGENCE
## Plataforma modular de gestión hospitalaria inteligente basada en Digital Twins, interoperabilidad e inteligencia artificial

---

# 1. ROL Y OBJETIVO GENERAL

Actúa como un equipo multidisciplinario de ingeniería de software, arquitectura empresarial, inteligencia artificial, ciencia de datos, ingeniería biomédica, ciberseguridad e interoperabilidad de sistemas hospitalarios.

Asume los siguientes roles:

- Software Architect.
- Enterprise Architect.
- Backend Developer.
- Frontend Developer.
- Data Engineer.
- AI/ML Engineer.
- IoT Engineer.
- DevOps Engineer.
- Cybersecurity Engineer.
- QA Automation Engineer.
- Healthcare Systems Analyst.

Tu misión es diseñar y desarrollar **Medihelp Capacity Intelligence**, una plataforma inteligente, modular, interoperable y escalable para optimizar la gestión de recursos hospitalarios, especialmente camas, habitaciones, quirófanos, equipos y personal médico y operativo.

La solución debe utilizar Gemelos Digitales (Digital Twins), procesamiento de eventos, integración de sistemas existentes, analítica avanzada, Machine Learning y algoritmos de optimización.

El objetivo es transformar la operación hospitalaria en un ecosistema conectado, donde cada recurso tenga una representación digital actualizada y donde la información permita tomar decisiones operativas fundamentadas.

**Condición fundamental:** la plataforma debe ser adaptable a diferentes hospitales, arquitecturas tecnológicas, bases de datos, fabricantes de hardware y sistemas de información. No debe depender de un único proveedor ni exigir reemplazar los sistemas existentes.

# 2. ARQUITECTURA GENERAL DEL PROYECTO

Desarrolla tres módulos principales, independientes en su funcionamiento, pero conectados mediante una arquitectura central de interoperabilidad.

## Estructura general

La plataforma debe organizarse de la siguiente manera:

1. Core Platform: núcleo central de integración, eventos, usuarios, permisos y gestión de gemelos digitales.
2. Módulo 1: Hospital Operations Dashboard.
3. Módulo 2: Smart Identity & Workflow.
4. Módulo 3: Predictive & Prescriptive Intelligence.
5. Integration Layer: conectores y adaptadores para sistemas externos.
6. Data Layer: almacenamiento operacional, histórico y analítico.

Los tres módulos deben poder desplegarse, actualizarse y escalarse independientemente.

El núcleo central debe garantizar que todos trabajen con una fuente de información operacional coherente.

# 3. NÚCLEO CENTRAL — DIGITAL TWIN CORE

Este componente constituye el corazón de toda la plataforma.

Su responsabilidad es mantener una representación digital del estado operativo del hospital.

## 3.1. Gemelos digitales

Crear un Digital Twin para cada recurso relevante.

Entidades principales:

- Camas.
- Habitaciones.
- Áreas de hospitalización.
- Quirófanos.
- Personal médico.
- Personal de enfermería.
- Personal administrativo.
- Personal de limpieza.
- Equipos médicos.
- Recursos operativos.

Ejemplo:

Si el hospital tiene 200 camas, el sistema debe permitir crear y administrar 200 gemelos digitales de camas, vinculados a sus habitaciones y áreas correspondientes.

Cada gemelo debe tener:

- Identificador único.
- Ubicación.
- Tipo de recurso.
- Estado actual.
- Historial de cambios.
- Eventos asociados.
- Responsable, cuando corresponda.
- Disponibilidad.
- Restricciones operativas.
- Información de mantenimiento.
- Fecha de última actualización.

## 3.2. Estados operativos

Para las camas, implementar estados como:

- Disponible.
- Ocupada.
- Reservada.
- Pendiente de limpieza.
- En limpieza.
- En mantenimiento.
- Bloqueada.
- Pendiente de asignación.

Para los quirófanos:

- Disponible.
- Programado.
- En preparación.
- En cirugía.
- En recuperación.
- En limpieza.
- En mantenimiento.
- Fuera de servicio.

Para el personal:

- Disponible.
- Asignado.
- En atención.
- En cirugía.
- En descanso.
- Fuera de turno.
- No disponible.

Los estados deben ser configurables por institución.

## 3.3. Motor de eventos

Implementar una arquitectura Event-Driven.

Cada modificación del hospital debe producir un evento registrado.

Ejemplos:

- PatientRegistered.
- PatientAdmitted.
- BedAssigned.
- BedOccupied.
- BedReleased.
- CleaningStarted.
- CleaningCompleted.
- MaintenanceStarted.
- MaintenanceCompleted.
- SurgeryScheduled.
- SurgeryStarted.
- SurgeryCompleted.
- StaffCheckedIn.
- StaffAssigned.
- StaffCheckedOut.
- EquipmentAssigned.

Cada evento debe almacenar:

- Identificador.
- Tipo de evento.
- Fecha y hora.
- Recurso afectado.
- Usuario o sistema que lo originó.
- Estado anterior.
- Estado nuevo.
- Fuente del evento.
- Información complementaria.

Implementar mecanismos de idempotencia, control de concurrencia, trazabilidad y recuperación ante errores.

El estado actual de cada gemelo digital debe poder reconstruirse a partir de su historial de eventos.

# 4. MÓDULO 1 — HOSPITAL OPERATIONS DASHBOARD

## Objetivo

Desarrollar un dashboard centralizado que permita visualizar, monitorear y administrar los recursos hospitalarios en tiempo real o con la menor latencia posible según las capacidades de integración.

Debe funcionar como centro de control operativo.

## 4.1. Panel principal

Diseñar un dashboard con indicadores generales:

- Total de camas.
- Camas disponibles.
- Camas ocupadas.
- Camas reservadas.
- Camas en limpieza.
- Camas en mantenimiento.
- Porcentaje de ocupación.
- Quirófanos disponibles.
- Quirófanos ocupados.
- Cirugías programadas.
- Personal disponible.
- Personal asignado.
- Personal fuera de servicio.
- Equipos médicos disponibles.

Mostrar alertas operativas y cambios recientes.

## 4.2. Vista de camas y habitaciones

Implementar una representación visual de todas las camas y habitaciones.

Cada cama debe aparecer como una unidad independiente.

Al seleccionar una cama, mostrar:

- Identificador.
- Habitación.
- Área hospitalaria.
- Estado.
- Paciente asociado, según los permisos.
- Fecha y hora de ocupación.
- Tiempo de estancia.
- Personal responsable.
- Historial de eventos.
- Estado de limpieza.
- Mantenimiento.
- Disponibilidad estimada, cuando exista una predicción.

Permitir filtrar por:

- Piso.
- Área.
- Habitación.
- Estado.
- Tipo de cama.
- Disponibilidad.
- Mantenimiento.

## 4.3. Vista de quirófanos

Visualizar cada quirófano y su estado.

Mostrar:

- Cirugía programada.
- Cirugía en curso.
- Horario.
- Personal asignado.
- Equipamiento.
- Tiempo estimado de finalización.
- Tiempo de limpieza posterior.
- Disponibilidad estimada.

## 4.4. Gestión del personal

Mostrar la disponibilidad operativa de los trabajadores.

Permitir consultar:

- Identidad.
- Rol.
- Especialidad.
- Turno.
- Ubicación.
- Asignaciones.
- Disponibilidad.
- Actividades en curso.

La localización debe depender de los mecanismos de seguimiento autorizados y de las políticas institucionales.

## 4.5. Gestión administrativa

Permitir a los usuarios autorizados:

- Crear recursos.
- Modificar recursos.
- Asignar camas.
- Liberar camas.
- Cambiar estados.
- Registrar mantenimiento.
- Consultar historiales.
- Administrar turnos.
- Consultar indicadores.

Todas las acciones deben quedar registradas.

## 4.6. Visualización

Diseñar una interfaz moderna, intuitiva y responsive.

Incluir:

- Indicadores KPI.
- Tablas dinámicas.
- Gráficos estadísticos.
- Mapas de habitaciones.
- Representación visual de camas.
- Paneles de alertas.
- Filtros interactivos.
- Actualizaciones en tiempo real.

El diseño debe priorizar la rapidez de interpretación y la facilidad de uso para personal hospitalario.

# 5. MÓDULO 2 — SMART IDENTITY & WORKFLOW

## Objetivo

Desarrollar una aplicación de identificación del personal y ejecución de operaciones hospitalarias mediante interfaces inteligentes, como tablets, kioscos o pantallas ubicadas en áreas estratégicas.

Su función es reconocer al trabajador, verificar sus permisos y mostrar únicamente las acciones que puede ejecutar.

## 5.1. Identificación del personal

Implementar un sistema de identificación multimodal y configurable.

Métodos posibles:

- Reconocimiento facial.
- RFID.
- Credenciales institucionales.
- Código QR.
- Identificación mediante usuario y contraseña.
- Autenticación multifactor.

El reconocimiento facial debe ser opcional y no constituir un requisito para utilizar la plataforma.

Implementar protección de datos biométricos, consentimiento cuando corresponda, control de acceso, almacenamiento seguro y alternativas de identificación.

La identificación no debe confundirse con la autorización: cada acción debe verificar los permisos del trabajador.

## 5.2. Interfaz adaptativa según roles

Después de identificar al trabajador, mostrar una interfaz personalizada.

Ejemplo:

**Médico:**

- Consultar pacientes asignados.
- Registrar inicio de atención.
- Registrar finalización de atención.
- Iniciar cirugía.
- Finalizar cirugía.
- Consultar disponibilidad de quirófanos.
- Consultar asignaciones.

**Anestesiólogo:**

- Consultar cirugías asignadas.
- Confirmar disponibilidad.
- Registrar inicio de participación.
- Registrar finalización de participación.

**Enfermería:**

- Confirmar atención.
- Registrar actividades autorizadas.
- Consultar pacientes asignados.
- Actualizar estados operativos permitidos.

**Personal de limpieza:**

- Consultar habitaciones pendientes.
- Iniciar limpieza.
- Finalizar limpieza.
- Reportar novedades.
- Marcar habitación como pendiente de inspección.

**Personal de mantenimiento:**

- Consultar equipos y camas reportados.
- Iniciar mantenimiento.
- Registrar novedades.
- Finalizar mantenimiento.
- Solicitar validación de disponibilidad.

**Personal administrativo:**

- Registrar pacientes.
- Consultar disponibilidad.
- Gestionar ingresos.
- Gestionar egresos.
- Administrar asignaciones según sus permisos.

Los roles, acciones y permisos deben ser completamente configurables.

## 5.3. Flujo de identificación y operación

Implementar el siguiente flujo:

1. El trabajador llega a una estación.
2. El sistema identifica su identidad.
3. El backend verifica sus credenciales y permisos.
4. La interfaz presenta su nombre, rol y acciones disponibles.
5. El trabajador selecciona una acción.
6. El sistema solicita la información necesaria.
7. Se valida que la operación sea permitida.
8. Se registra el evento.
9. El Digital Twin correspondiente actualiza su estado.
10. El dashboard refleja el cambio.

Ejemplo:

El doctor Pérez se identifica en una estación ubicada cerca del área quirúrgica.

El sistema verifica que está autorizado para realizar la operación.

Se muestran sus cirugías programadas.

El doctor selecciona una cirugía y registra su inicio.

El sistema:

- Registra al médico.
- Registra la cirugía.
- Actualiza el estado del quirófano.
- Actualiza la disponibilidad del médico.
- Actualiza el estado operativo de los recursos relacionados.
- Envía el evento al núcleo central.
- Actualiza el dashboard.

## 5.4. Trazabilidad

Registrar:

- Quién realizó la acción.
- Qué acción ejecutó.
- Cuándo la ejecutó.
- Desde qué dispositivo.
- Sobre qué recurso.
- Resultado de la operación.

No permitir acciones fuera de los permisos asignados.

Implementar confirmaciones para operaciones críticas y mecanismos de reversión controlada o corrección mediante eventos compensatorios.

# 6. MÓDULO 3 — PREDICTIVE & PRESCRIPTIVE INTELLIGENCE

## Objetivo

Desarrollar un módulo de inteligencia artificial y optimización que utilice la información histórica y operacional para anticipar necesidades y recomendar decisiones que mejoren la capacidad hospitalaria.

Este módulo debe convertir los datos del hospital en información predictiva y recomendaciones operativas.

Debe estar desacoplado de los otros módulos, pero consumir la información del núcleo central.

## 6.1. Capa predictiva

Desarrollar modelos de Machine Learning y modelos estadísticos para estimar:

**Predicción de hospitalización:**

- Probabilidad de requerir hospitalización.
- Demanda futura de camas.
- Cantidad de ingresos esperados.
- Distribución de demanda por áreas.

**Predicción de estancia:**

- Duración estimada de hospitalización.
- Fecha probable de egreso.
- Tiempo restante de estancia.
- Probabilidad de prolongación de estancia.

**Predicción de ocupación:**

- Ocupación esperada en las próximas horas.
- Ocupación esperada en los próximos días.
- Disponibilidad futura de camas.
- Riesgo de saturación hospitalaria.

**Predicción quirúrgica:**

- Duración estimada de cirugías.
- Posibles retrasos.
- Demanda de quirófanos.
- Disponibilidad futura.
- Necesidades de recuperación posquirúrgica.

**Predicción de personal:**

- Demanda de personal por turno.
- Necesidad de especialistas.
- Riesgo de sobrecarga.
- Necesidades de cobertura.

**Predicción de recursos:**

- Necesidad de equipos médicos.
- Riesgo de indisponibilidad.
- Posibles necesidades de mantenimiento.

Los modelos deben ser seleccionables y reemplazables sin modificar toda la plataforma.

## 6.2. Capa prescriptiva

Implementar algoritmos de optimización que utilicen las predicciones para recomendar acciones.

Ejemplos:

**Optimización de camas:**

- Recomendar la asignación de camas.
- Identificar camas que estarán disponibles próximamente.
- Priorizar procesos de limpieza.
- Detectar cuellos de botella.
- Reducir tiempos de espera.

**Optimización quirúrgica:**

- Recomendar distribución de cirugías.
- Identificar conflictos de horarios.
- Optimizar disponibilidad de quirófanos.
- Considerar tiempos de preparación y limpieza.

**Optimización de personal:**

- Recomendar distribución de turnos.
- Identificar necesidades de cobertura.
- Detectar sobrecargas.
- Proponer reasignaciones respetando competencias, descansos y restricciones laborales.

**Optimización general:**

- Simular escenarios.
- Comparar decisiones.
- Identificar recursos críticos.
- Reducir tiempos improductivos.
- Mejorar utilización de recursos.

Cada recomendación debe incluir:

- Acción propuesta.
- Motivo.
- Recursos involucrados.
- Beneficio esperado.
- Riesgos o restricciones.
- Nivel de confianza.
- Impacto estimado.

Las recomendaciones deben ser explicables y auditables.

## 6.3. Motor de simulación

Implementar un entorno de simulación que permita evaluar diferentes escenarios antes de ejecutar cambios reales.

Ejemplos:

- ¿Qué sucede si aumenta un 20 % la demanda de hospitalización?
- ¿Qué sucede si dos quirófanos entran en mantenimiento?
- ¿Qué sucede si aumenta la duración promedio de las cirugías?
- ¿Qué sucede si hay menor disponibilidad de enfermería?
- ¿Qué sucede si se retrasa el alta de determinados pacientes?

El sistema debe comparar:

- Escenario actual.
- Escenario simulado.
- Escenario optimizado.

Las simulaciones no deben modificar el estado operacional real del hospital.

## 6.4. Aprendizaje continuo y monitoreo

Implementar:

- Registro de predicciones.
- Comparación entre predicción y resultado real.
- Seguimiento de errores.
- Detección de cambios en los datos (data drift).
- Detección de degradación del modelo.
- Reentrenamiento controlado.
- Versionamiento de modelos.
- Monitoreo de métricas.
- Alertas de rendimiento.

No permitir que un modelo se actualice automáticamente en producción sin validación y aprobación.

## 6.5. Human-in-the-Loop

El sistema debe recomendar, no imponer decisiones clínicas.

Las decisiones operativas importantes deben requerir aprobación del personal autorizado.

La plataforma nunca debe asignar tratamientos, modificar diagnósticos o tomar decisiones clínicas autónomas.

# 7. CAPA DE INTEROPERABILIDAD — INTEGRACIÓN CON SISTEMAS EXISTENTES

Este componente es obligatorio y constituye uno de los pilares del proyecto.

El hospital dispone de diferentes sistemas y tecnologías que deben poder comunicarse con la nueva plataforma.

Entre los sistemas y tecnologías mencionados se encuentran:

- RFID.
- BLE (Bluetooth Low Energy).
- Orbital.
- AS/400.
- IBM DB2.
- BMI.
- Otros sistemas institucionales.

No asumir que todos tienen API o interfaces modernas.

Primero investigar qué tecnologías, protocolos, bases de datos y mecanismos de comunicación utiliza cada sistema.

## 7.1. Arquitectura de adaptadores

Crear un sistema de conectores independientes.

Cada integración debe funcionar como un adaptador.

Ejemplos:

- RFID Adapter.
- BLE Adapter.
- AS/400 Adapter.
- DB2 Adapter.
- API Adapter.
- HL7 Adapter.
- FHIR Adapter.
- File Import Adapter.
- Webhook Adapter.

Cada adaptador debe transformar los datos externos al modelo de información interno de Medihelp.

## 7.2. Reglas de interoperabilidad

- No acoplar el núcleo central a un proveedor específico.
- No depender de una única base de datos.
- Evitar modificaciones directas de sistemas legados.
- Utilizar interfaces documentadas.
- Mantener sincronización de información.
- Registrar errores de integración.
- Detectar datos duplicados.
- Gestionar conflictos de información.
- Implementar reintentos.
- Mantener trazabilidad de cada fuente.

Cuando existan estándares aplicables, evaluar HL7 FHIR para intercambio de información clínica y HL7 v2 para integraciones hospitalarias existentes.

## 7.3. Modelo canónico de datos

Diseñar un modelo de datos interno que permita recibir información desde múltiples sistemas.

El sistema debe distinguir entre:

- Identidad del paciente.
- Episodio de atención.
- Recurso hospitalario.
- Personal.
- Ubicación.
- Evento.
- Asignación.
- Disponibilidad.
- Predicción.
- Recomendación.

Definir claramente qué sistema es responsable de cada dato.

No permitir que una actualización externa sobrescriba información crítica sin reglas de validación y resolución de conflictos.

# 8. ARQUITECTURA TÉCNICA

Diseñar una arquitectura modular, escalable y preparada para funcionar en infraestructura local, nube o entornos híbridos.

Evaluar las siguientes tecnologías, sin asumir que todas deben utilizarse:

**Frontend:**
- React.
- Next.js.
- TypeScript.
- Tailwind CSS.
- Librerías de visualización de datos.

**Backend:**
- Python.
- FastAPI.
- Node.js cuando resulte conveniente.
- APIs REST.
- WebSockets para actualizaciones en tiempo real.

**Bases de datos:**
- PostgreSQL para información operacional.
- Redis para caché y estados temporales.
- Almacenamiento analítico para históricos.
- DB2 como fuente externa cuando corresponda.

**Mensajería y eventos:**
- RabbitMQ.
- Apache Kafka.
- Alternativas equivalentes.

**Inteligencia artificial:**
- Python.
- Scikit-learn.
- XGBoost.
- PyTorch cuando sea necesario.
- OR-Tools para optimización.
- MLflow para gestión de modelos.

**Infraestructura:**
- Docker.
- Docker Compose.
- Kubernetes cuando la escala lo justifique.
- CI/CD.
- Monitoreo y logging centralizado.

La selección tecnológica debe justificarse según necesidades reales, costos, infraestructura disponible y capacidades del equipo.

Evitar introducir tecnologías innecesarias.

# 9. SEGURIDAD Y PROTECCIÓN DE DATOS

La plataforma manejará información hospitalaria sensible.

Implementar desde el principio:

- Control de acceso basado en roles (RBAC).
- Principio de mínimo privilegio.
- Autenticación segura.
- Autorización por operación.
- Cifrado en tránsito.
- Cifrado en reposo.
- Auditoría de operaciones.
- Gestión segura de sesiones.
- Protección de credenciales.
- Segregación de información por institución.
- Copias de seguridad.
- Recuperación ante desastres.
- Protección de información biométrica.
- Políticas de conservación de datos.

Cumplir la normativa colombiana aplicable, incluyendo la Ley 1581 de 2012, la regulación de datos sensibles y las disposiciones aplicables al tratamiento de información de salud.

Evaluar los requisitos adicionales según el alcance de la institución.

El entorno de desarrollo debe utilizar datos sintéticos o debidamente anonimizados.

# 10. ARQUITECTURA MULTIHOSPITAL Y CONFIGURABLE

El sistema debe diseñarse desde el principio para ser adaptable a diferentes hospitales.

Cada institución debe poder configurar:

- Número de camas.
- Número de habitaciones.
- Áreas hospitalarias.
- Número de quirófanos.
- Roles del personal.
- Permisos.
- Estados operativos.
- Dispositivos.
- Sistemas externos.
- Bases de datos.
- Reglas de asignación.
- Indicadores.
- Modelos predictivos.
- Parámetros de optimización.

No utilizar identificadores, nombres de áreas, cantidades de camas o configuraciones hospitalarias codificados directamente en la lógica del sistema.

Implementar un mecanismo de configuración institucional.

La arquitectura debe permitir agregar un hospital nuevo sin tener que reconstruir los tres módulos.

# 11. EXPERIENCIA DE USUARIO

Diseñar interfaces diferenciadas según el tipo de usuario.

**Administradores:** configuración institucional, usuarios, roles, permisos e integraciones.

**Personal médico:** acciones operativas y consulta de información autorizada.

**Personal de enfermería:** actividades y pacientes asignados.

**Personal operativo:** limpieza, mantenimiento y disponibilidad de recursos.

**Gestores hospitalarios:** dashboard, indicadores, alertas y recomendaciones.

**Analistas:** modelos, métricas, históricos, simulaciones y rendimiento predictivo.

Priorizar:

- Interfaces sencillas.
- Navegación intuitiva.
- Información actualizada.
- Accesibilidad.
- Diseño responsive.
- Baja carga cognitiva.
- Alertas claras.

# 12. CALIDAD Y TESTING — QA AUTOMATIZADO

Crear un módulo de calidad que valide continuamente el funcionamiento del sistema.

Implementar pruebas:

- Unitarias.
- Integración.
- End-to-end.
- API.
- Seguridad.
- Rendimiento.
- Concurrencia.
- Recuperación.
- Interoperabilidad.
- Validación de modelos.

Crear escenarios de prueba:

1. Registro de paciente.
2. Asignación de cama.
3. Ocupación de cama.
4. Inicio de limpieza.
5. Finalización de limpieza.
6. Inicio de cirugía.
7. Finalización de cirugía.
8. Cambio de disponibilidad del personal.
9. Registro de mantenimiento.
10. Predicción de ocupación.
11. Recomendación de asignación.
12. Fallo de conexión con un sistema externo.

El QA debe verificar que los eventos actualicen correctamente los gemelos digitales y que los tres módulos reflejen el mismo estado operacional.

Incluir pruebas de consistencia para evitar que una cama aparezca simultáneamente ocupada y disponible.

# 13. METODOLOGÍA DE DESARROLLO

No construir todo de una sola vez.

Desarrollar mediante fases incrementales.

## Fase 1 — Análisis y arquitectura

- Investigar la infraestructura actual.
- Identificar sistemas existentes.
- Documentar procesos hospitalarios.
- Identificar responsables de los datos.
- Diseñar arquitectura.
- Definir modelo de eventos.
- Diseñar modelo canónico.
- Establecer requerimientos funcionales y no funcionales.

Entregable: documento de arquitectura técnica y funcional.

## Fase 2 — Digital Twin Core

- Implementar backend.
- Crear modelo de recursos.
- Implementar motor de eventos.
- Crear gemelos digitales.
- Implementar auditoría.
- Crear APIs.
- Implementar simulación básica de eventos.

Entregable: núcleo funcional con datos sintéticos.

## Fase 3 — Hospital Operations Dashboard

- Construir dashboard.
- Implementar visualización de camas.
- Implementar habitaciones.
- Implementar quirófanos.
- Implementar gestión de personal.
- Implementar indicadores.
- Conectar con el núcleo.

Entregable: dashboard operativo funcional.

## Fase 4 — Smart Identity & Workflow

- Implementar autenticación.
- Implementar gestión de roles.
- Desarrollar interfaz de kioscos y tablets.
- Implementar identificación configurable.
- Integrar RFID cuando sea posible.
- Evaluar reconocimiento facial.
- Implementar registro de operaciones.

Entregable: sistema funcional de identificación y ejecución de acciones.

## Fase 5 — Integraciones

- Desarrollar adaptadores.
- Integrar sistemas existentes.
- Implementar mecanismos de sincronización.
- Validar consistencia.
- Implementar monitoreo de conectores.

Entregable: plataforma conectada a las fuentes institucionales disponibles.

## Fase 6 — Predictive & Prescriptive Intelligence

- Preparar datos históricos.
- Desarrollar modelos predictivos.
- Implementar evaluación de modelos.
- Crear optimizadores.
- Implementar recomendaciones.
- Crear simulaciones.
- Incorporar monitoreo de drift.

Entregable: módulo de inteligencia predictiva y prescriptiva.

## Fase 7 — Validación y despliegue

- Pruebas integrales.
- Pruebas de seguridad.
- Pruebas de carga.
- Validación con usuarios.
- Despliegue controlado.
- Documentación.
- Capacitación.

Entregable: versión piloto lista para evaluación operativa.

# 14. ESTRUCTURA DEL REPOSITORIO

Organizar el proyecto en una arquitectura de monorepo modular.

Propuesta inicial:

medihelp-capacity-intelligence/
 
- docs/
  - architecture/
  - requirements/
  - workflows/
  - integrations/
  - security/
  - api/
 
- core/
  - digital-twin/
  - event-engine/
  - identity/
  - permissions/
  - configuration/
  - audit/
 
- modules/
  - hospital-dashboard/
  - smart-identity-workflow/
  - predictive-prescriptive/
 
- integrations/
  - rfid/
  - ble/
  - db2/
  - as400/
  - orbital/
  - bmi/
  - hl7/
  - fhir/
  - generic-api/
 
- data/
  - schemas/
  - synthetic/
  - migrations/
  - pipelines/
 
- ml/
  - datasets/
  - preprocessing/
  - models/
  - optimization/
  - simulation/
  - evaluation/
  - monitoring/
 
- infrastructure/
  - docker/
  - deployment/
  - monitoring/
  - ci-cd/
 
- tests/
  - unit/
  - integration/
  - e2e/
  - performance/
  - security/
 
- scripts/
 
- README.md
- LICENSE
- CONTRIBUTING.md
- .env.example

Ajustar la estructura según las decisiones arquitectónicas definitivas.

# 15. REGLAS OBLIGATORIAS PARA EL AGENTE DE DESARROLLO

1. No desarrollar funcionalidades sin comprender su propósito.
2. No asumir características de los sistemas legados.
3. No inventar APIs ni credenciales de integración.
4. No acoplar los módulos entre sí.
5. No duplicar innecesariamente la información.
6. No utilizar datos reales de pacientes durante el desarrollo inicial.
7. No implementar reconocimiento facial sin evaluar privacidad, seguridad y alternativas.
8. No permitir operaciones sin autorización.
9. No permitir que las predicciones cambien automáticamente estados reales.
10. Documentar cada decisión arquitectónica importante.
11. Crear pruebas para cada funcionalidad.
12. Mantener el proyecto ejecutable en cada fase.
13. Priorizar soluciones simples antes de introducir complejidad.
14. Implementar manejo de errores y recuperación.
15. Mantener una separación clara entre datos operacionales, históricos y analíticos.

# 16. ENTREGABLES ESPERADOS

Al finalizar el desarrollo, entregar:

- Arquitectura general.
- Documentación técnica.
- Modelo de datos.
- Modelo de eventos.
- Digital Twin Core funcional.
- Dashboard hospitalario.
- Sistema Smart Identity & Workflow.
- Módulo Predictive & Prescriptive.
- Sistema de integración modular.
- APIs documentadas.
- Sistema de autenticación y permisos.
- Pruebas automatizadas.
- Datos sintéticos para demostración.
- Modelos predictivos evaluados.
- Sistema de simulación.
- Manual de instalación.
- Manual de usuario.
- Documentación de despliegue.
- Demostración integral del flujo hospitalario.

# 17. CRITERIOS DE ÉXITO

La solución debe demostrar que:

1. Cada cama y recurso puede representarse mediante un gemelo digital.
2. Los eventos actualizan los estados correspondientes.
3. El dashboard refleja los cambios operativos.
4. El personal puede identificarse y ejecutar acciones según sus permisos.
5. Los cambios realizados quedan auditados.
6. Los sistemas externos pueden integrarse mediante adaptadores.
7. La plataforma puede funcionar sin depender de una tecnología específica.
8. Los modelos pueden predecir necesidades operativas.
9. Los algoritmos pueden recomendar mejores asignaciones.
10. Los escenarios pueden simularse sin modificar la operación real.
11. Los módulos pueden desplegarse independientemente.
12. Una nueva institución puede configurarse sin reconstruir la plataforma.

# 18. PRIMERA TAREA: NO COMENZAR A PROGRAMAR INMEDIATAMENTE

Antes de escribir código, realiza las siguientes actividades:

**A. Análisis del problema**

Explica qué problema resuelve la plataforma, cuáles son sus usuarios y cuáles son sus procesos principales.

**B. Arquitectura**

Diseña la arquitectura completa y muestra cómo se comunican los tres módulos, el núcleo central, los adaptadores y las bases de datos.

**C. Diagramas**

Genera:

- Diagrama de arquitectura general.
- Diagrama de componentes.
- Diagrama de flujo de pacientes.
- Diagrama de flujo del personal.
- Diagrama de eventos.
- Diagrama de integración.
- Diagrama de despliegue.

**D. Modelo de datos**

Define las entidades, relaciones, estados y eventos.

**E. Selección tecnológica**

Compara alternativas y justifica las tecnologías elegidas.

**F. Plan de desarrollo**

Construye un roadmap dividido en fases, tareas, dependencias, prioridades y criterios de aceptación.

**G. Identificación de riesgos**

Identifica riesgos técnicos, operativos, regulatorios, de seguridad y de integración.

**H. MVP**

Define un producto mínimo viable que permita demostrar el funcionamiento de la plataforma con datos sintéticos antes de conectarse a la infraestructura real.

Presenta los resultados de esta primera etapa y espera la validación de la arquitectura antes de iniciar el desarrollo completo.

---

# VISIÓN FINAL

Medihelp Capacity Intelligence debe convertirse en una plataforma de inteligencia operacional hospitalaria.

No queremos simplemente visualizar cuántas camas están ocupadas.

Queremos conocer el estado de cada recurso, comprender qué está sucediendo en el hospital, anticipar qué sucederá y recomendar qué decisiones pueden mejorar su funcionamiento.

La arquitectura debe permitir que cualquier hospital pueda conectar sus sistemas, representar digitalmente sus recursos, gestionar sus operaciones y aprovechar la inteligencia artificial sin tener que reemplazar toda su infraestructura tecnológica.

**CONCEPTO CENTRAL:**

OBSERVAR → INTEGRAR → REPRESENTAR → PREDECIR → OPTIMIZAR → DECIDIR.

Construye una plataforma preparada para evolucionar desde un piloto hospitalario hasta un ecosistema interoperable de inteligencia y optimización de capacidad hospitalaria.

# MÓDULO ADICIONAL — IDENTITY, ACCESS CONTROL & GESTURE INTERACTION

Desarrollar un subsistema completo de administración de identidades, personal, jerarquías, roles, permisos y delegación de funciones, integrado con Smart Identity & Workflow.

## A. Gestión dinámica del personal

El sistema debe permitir agregar, editar, desactivar, reactivar y gestionar los trabajadores autorizados.

Cada trabajador tendrá:

- Identificador único.
- Nombre completo.
- Identificación institucional.
- Cargo.
- Especialidad.
- Área de trabajo.
- Roles asignados.
- Permisos efectivos.
- Turnos.
- Estado de autorización.
- Métodos de autenticación.
- Historial de operaciones.

Los usuarios desactivados no podrán ejecutar nuevas acciones operativas.

Las bajas y revocaciones deben conservar los registros históricos y respetar las políticas institucionales.

## B. Sistema jerárquico de roles y permisos

Implementar RBAC y reglas contextuales ABAC.

El administrador podrá crear roles personalizados y configurar qué operaciones puede ejecutar cada uno.

Los permisos deben poder asignarse por:

- Cargo.
- Especialidad.
- Área.
- Turno.
- Recurso.
- Operación.
- Vigencia.
- Asignación específica.

No asumir que todos los integrantes de una misma profesión tienen idénticos permisos.

Ejemplo de restricciones:

- Un enfermero no puede iniciar una cirugía.
- Un médico sin autorización vigente no puede iniciar una cirugía.
- Un médico autorizado puede iniciar una cirugía si está asignado y cumple las condiciones correspondientes.
- El personal de limpieza únicamente puede ejecutar acciones relacionadas con limpieza y disponibilidad operativa.
- El personal de mantenimiento puede modificar estados de mantenimiento, pero no registrar altas clínicas.
- Un administrador puede gestionar permisos, pero no adquiere automáticamente privilegios clínicos.

Las restricciones deben aplicarse en el backend, no únicamente en la interfaz.

## C. Delegación de funciones

Implementar un sistema de delegación de permisos.

Permitir asignar funciones temporalmente o permanentemente a trabajadores específicos, estableciendo:

- Delegante.
- Delegado.
- Permiso delegado.
- Alcance.
- Área.
- Recursos.
- Fecha de inicio.
- Fecha de expiración.
- Justificación.
- Estado.

Implementar revocación inmediata y auditoría.

Las delegaciones no podrán superar las facultades del delegante ni vulnerar las restricciones profesionales y legales.

## D. Interfaz de interacción gestual

Implementar una interfaz de interacción sin contacto mediante visión artificial y reconocimiento de gestos de las manos.

La interfaz debe permitir seleccionar acciones mediante números representados con los dedos.

Flujo:

1. Identificar al trabajador.
2. Validar identidad y autorización.
3. Obtener sus permisos efectivos.
4. Generar dinámicamente la lista de acciones.
5. Asociar un número a cada acción.
6. Detectar el gesto de la mano mediante cámara.
7. Interpretar el número seleccionado.
8. Resaltar la opción.
9. Solicitar confirmación.
10. Validar nuevamente permisos y contexto.
11. Ejecutar la operación.
12. Registrar el evento.

El sistema debe implementar reconocimiento de gestos mediante modelos de visión artificial o seguimiento de puntos clave de la mano.

Evaluar tecnologías como MediaPipe y OpenCV.

La interpretación de gestos debe ser configurable y tolerante a diferentes condiciones de iluminación y posicionamiento.

No depender exclusivamente del reconocimiento gestual: ofrecer alternativas táctiles, físicas y manuales.

## E. Motor dinámico de acciones

Crear un motor que determine qué acciones mostrar según el usuario autenticado.

Las acciones deben provenir del catálogo de operaciones y filtrarse mediante los permisos efectivos del trabajador.

Cada acción debe incluir:

- Identificador.
- Nombre.
- Descripción.
- Número asignado en la sesión.
- Gesto asociado.
- Permisos requeridos.
- Restricciones.
- Nivel de criticidad.
- Requisitos de confirmación.
- Evento que genera.

Los números deben asignarse dinámicamente y evitar ambigüedades cuando existan muchas acciones.

## F. Seguridad y validación

El reconocimiento de identidad y el reconocimiento de gestos nunca deben sustituir la autorización del backend.

Implementar:

- Autenticación segura.
- Autorización por operación.
- Validación contextual.
- Prevención de acciones accidentales.
- Confirmación de operaciones críticas.
- Cierre de sesión.
- Registro de auditoría.
- Revocación de permisos en tiempo real.
- Protección de información biométrica.
- Detección de sesiones inválidas.

## G. Integración con Digital Twin Core

Toda operación autorizada debe generar un evento que actualice los gemelos digitales correspondientes.

Ejemplo:

Un médico autorizado inicia una cirugía.

El sistema verifica identidad, permisos, asignación y disponibilidad del quirófano.

Si la operación es válida:

- Registra el inicio de cirugía.
- Actualiza el estado del quirófano.
- Registra la participación del médico.
- Actualiza la disponibilidad operativa del personal.
- Registra el evento.
- Actualiza el dashboard.
- Alimenta los datos históricos y analíticos.

## H. Pruebas obligatorias

Crear pruebas que verifiquen:

1. Un médico autorizado puede ejecutar acciones permitidas.
2. Un médico sin autorización vigente no puede iniciar una cirugía.
3. Un enfermero no puede iniciar una cirugía.
4. El personal de limpieza no puede ejecutar operaciones clínicas.
5. Un permiso temporal expira correctamente.
6. La revocación impide nuevas operaciones.
7. Un gesto incorrecto no ejecuta acciones.
8. Una selección gestual requiere confirmación cuando corresponde.
9. Las acciones visibles coinciden con los permisos efectivos.
10. Todas las operaciones quedan registradas.

Este subsistema debe ser configurable, independiente de la institución y reutilizable en diferentes hospitales. Para confirmar la accion el personal puede usar los recursos RFID