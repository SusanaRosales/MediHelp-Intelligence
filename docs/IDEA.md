# Medihelp Capacity Intelligence

Plataforma Inteligente de Predicción, Optimización y Gestión de la Capacidad Hospitalaria.

## Descripción general y arquitectura de la propuesta

Medihelp Capacity Intelligence sera una plataforma tecnológica basada en Inteligencia Artificial, Ciencia de Datos y Optimización Matemática, diseñada para mejorar la gestión de la capacidad instalada hospitalaria mediante la predicción de estancias, anticipación de egresos, disponibilidad real de habitaciones y asignación inteligente de camas. Esta solución debera integrar información histórica y operativa de la institución, incluyendo ingresos, egresos, diagnósticos, características de los pacientes, procedimientos, cirugías programadas, tiempos de facturación, limpieza, desinfección y alistamiento de habitaciones. A partir de esta información, desarrolla modelos predictivos capaces de estimar la duración de la hospitalización, calcular probabilidades de egreso en diferentes horizontes temporales y anticipar cuándo una cama estará realmente disponible para recibir a un nuevo paciente.

## Flujo del Proceso

### Pre-estancia

Antes de llegar al punto de atencion, se debe verificar que la sede cuente con la capacidad permitida teniendo en cuenta leyes que rigen a los hospitales como tener un margen del 15% ante emergencias. (Si por ejemplo hay 100 camas 85 pueden estar ocupadas y 15 estar disponibles, no es un porcentaje fijo puede estar entre 80 y 90 camas ocupadas, estos parametros son variables). Por tanto necesita el dato de la ocupacion en tiempo real del punto de atencion, para que con tiempo pueda dirigirse a otra instancia. Lo anterior es si es una urgencia (Traen al paciente en ambulancia), en caso de que el paciente venga por sus propios medios se pasa al siguiente punto

Usuario encargado de este modulo: CRUE o Triage

Observacion: Este modulo debe ser facil de usar, al tratarse de una emergencia el tiempo es valioso y por tanto la digitacion de la informacion y el resultado no puede ser demorado, por lo que se debe tener en cuenta que el usuario no tenga que hacer mucho trabajo manual.

### Ingreso en el punto de atencion

En este punto en el que el paciente llega, se hace un estudio para verificar si es necesario o no hospitalizarlo. Si en el punto anterior, el paciente llega de urgencias pasa este punto y se valida luego (Primero la vida humana, antes que la capacidad hospitalaria, esto gracias al margen de seguridad). Volviendo al paciente, si este requiere hospitalizacion, se le asigna dependiendo las caracteristicas de su condicion, sino se le aplica tratamiento aplicado por el doctor y se registra su salida.

Usuario encargado de este modulo: Recepcion, Jefe en cargo

Observacion: Antes de hospitalizarlo (si es el caso), el medico o jefe en cargo debe dar el aval para hospitalizarlo en caso de ser necesario, en caso contrario no se aplica la hospitalizacion. La capa humana es primordial en esta etapa. Mas adelante con muchos mas datos, el programa puede sugerir y dar una explicacion de si es necesario hospitalizarlo o no.

### Estancia y evolucion

En este punto, el paciente se encuentra hospitalizado. Se hace el estudio de la probabilidad de estancia. De cuantos dias va a estar y que tratamientos va a recibir. En este punto se hace una prediccion para los dias de estancia y un margen que sumara o restara dias segun la evolucion qu etenga el paciente. Durante esta estancia el modelo y/o programa va a reentrenarse con los datos de los tratamientos o consideraciones medicas que se le den al paciente.

Usuario encargado de este modulo: Medico, Jefe en cargo

Observacion: El modelo se reentrena con los datos de los tratamientos o consideraciones medicas que se le den al paciente, esto para que el modelo aprenda de los nuevos datos y mejore su prediccion. Ademas, debe quedar registro de las consideraciones y decisiones del medico para realizar un efectivo tratamiento en el periodo en que el paciente se encuentra hospitalizado. Con el fin de mejorar el modelo y que el margen de error sea menor.

### Egreso, gestion del personal de limpieza y post-estancia

En este punto el paciente sale del hospital, teniendo en cuenta consideraciones del medico. Se hace un estudio de la probabilidad de re-ingreso (Esto se hace con datos historicos, en caso de que algun paciente vuelva, esto en caso que vuelva por la misma afeccion, si es por otro motivo cuenta como observacion nueva pero el mismo identificador, esto evita duplicados). Se le asigna el personal de limpieza, y se gestiona el horario de limpieza con el fin de limpiar la mayoria de habitaciones y camas en menor tiempo.

Usuario encargado de este modulo: Recepcion, Jefe en cargo

Observacion: Para que quede registrado el egreso del paciente se debe confirmar en el sistema, no se puede egresar a un paciente sin que este en verdad haya salido.



