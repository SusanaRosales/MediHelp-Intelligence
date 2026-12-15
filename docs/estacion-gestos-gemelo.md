# Estación con gestos, gemelo del paciente e historia clínica

Este documento describe el flujo de la estación, el registro de tratamientos y procedimientos, el gemelo digital del paciente, la exportación de la historia clínica y la simulación de un paciente nuevo. Los datos de la demostración son sintéticos.

## Estación

La estación está en `/estacion?dispositivo=est-bloque`. La cámara se queda en el puesto: la imagen no viaja al motor.

### Cámara en espejo y recuadro de rostro

El video y el lienzo se muestran con `scaleX(-1)`, de modo que la persona se ve como en un espejo. MediaPipe sigue leyendo el fotograma original, así el conteo de dedos no se invierte.

A partir de los puntos de `FaceLandmarker` se calcula la caja del rostro. El lienzo dibuja un recuadro con esquinas. El estado visible es uno de estos:

- buscando rostro;
- rostro detectado;
- rostro reconocido, con el nombre de la plantilla guardada en ese navegador.

La mano se sigue dibujando para que el gesto quede a la vista.

### Opciones por rol, dedos y puño

Después de identificar a la persona, la estación lista las acciones de su cargo en ese dispositivo, numeradas y con un tope de ocho filas. Enfermería y medicina ven pacientes hospitalizados de su área y las acciones de tratamiento o procedimiento.

- Mostrar 1 a 5 dedos elige la fila con ese número, cuando el conteo se mantiene estable.
- Cerrar el puño confirma la fila elegida.
- Un número que no está en la lista no envía nada.
- Sin cámara, la credencial de identificación, el toque de la fila y el botón de confirmar siguen funcionando.

La estación no pide datos escritos. La fila ya trae la responsabilidad y, cuando hay un paciente, su alias. Tratamiento y procedimiento se guardan con el título de esa fila. `registrar_paciente` no aparece en la estación: el alias y el identificador no se pueden indicar con la mano. Esa acción sigue disponible para la simulación y para el motor.

### RFID cuando la acción lo exige

Si la acción tiene `exige_rfid`, el puño abre la indicación de acercar la credencial. No hay campo ni botón para escribir. El lector se escucha sin mostrar lo leído y, al terminar la lectura, la acción se registra. El valor de la sesión no sustituye esa lectura. Cancelar no pide texto.

En la demostración exigen RFID:

- iniciar cirugía;
- registrar tratamiento;
- registrar procedimiento;
- registrar egreso.

La institución puede cambiar esa exigencia por acción.

Cuando la credencial es válida, el evento guarda en su carga que la acción se confirmó con RFID, el autor y el dispositivo. No guarda el valor crudo de la credencial. El tramo del reporte anota «Confirmada con credencial RFID.»

## Tratamientos, procedimientos y gemelo del paciente

`registrar_tratamiento` la pueden declarar enfermería o medicina sobre un episodio hospitalizado. En la estación el nombre es el título de la fila, por ejemplo «Registrar tratamiento de Camila Restrepo». Guarda ese nombre, el autor y la hora.

`registrar_procedimiento` la pueden declarar medicina o cirugía sobre el mismo episodio. En la estación el nombre es el título de la fila. Guarda ese nombre, el autor y la hora.

Ambas quedan en tablas de historia clínica ligadas al paciente y al episodio. Al registrar o continuar un paciente se crea o actualiza su gemelo digital: identificador, alias, estado del episodio, cama actual e historial. El recurso del gemelo es de tipo `paciente`, con identificador `rec-pac-{paciente_id}`.

Al arrancar, `asegurar_historia` completa en bases ya existentes el catálogo, las asignaciones, las exigencias de RFID de la demostración y los gemelos de pacientes que falten.

### Pantallas

- En Gemelos, el filtro **Pacientes** lista los gemelos de paciente.
- La ficha `/control/gemelo/paciente/[id]` muestra el estado vivo, tratamientos, procedimientos, eventos e hitos.
- El botón **Descargar historia clínica (PDF)** pide el archivo al motor.

## Historia clínica en PDF

`GET /api/pacientes/{paciente_id}/historia.pdf` arma un PDF en el motor, sin depender de una impresora del navegador. Se puede pedir con el episodio abierto o ya cerrado.

El documento incluye:

- identificación del paciente y episodios;
- tratamientos;
- procedimientos;
- eventos, hitos y confirmaciones RFID;
- autores, horas, recursos y resultados.

Otras lecturas:

- `GET /api/pacientes` lista los gemelos de paciente;
- `GET /api/pacientes/{paciente_id}` devuelve la ficha viva.

## Simulación de un paciente nuevo

En Laboratorio, con sesión de simulación (`rfid-leon` o `rfid-ruiz`), el caso **Paciente nuevo** crea a **Camila Restrepo** (`PAC-NUEVO-001`). Si ese identificador ya existe, se genera otro con el mismo alias. El recorrido usa el mismo conducto de acciones que la estación:

1. Llegada por portería y registro en admisiones.
2. Aval de hospitalización y asignación de cama.
3. Confirmación de llegada por enfermería.
4. Tratamientos: valoración inicial, analgesia y control de signos.
5. Procedimiento: curación de herida, con RFID.
6. En cirugía general: programación, inicio y cierre de cirugía, con RFID.
7. Consideración médica, alta y egreso.
8. Limpieza de la cama.

Cada paso queda como evento. Al terminar, Laboratorio muestra el enlace al gemelo del paciente y el botón para bajar el PDF.

`POST /api/simulacion/paciente-nuevo` ejecuta el caso y devuelve el identificador del paciente, el episodio, la cama, el quirófano, la ruta del PDF y la ruta del gemelo.

En la estación, la misma persona sigue las filas que ya le corresponden: elige con la mano, confirma con el puño y acerca el RFID cuando la fila lo pide, sin escribir. El alta del paciente nuevo no está en esa lista.

## Credenciales útiles

| Persona | Credencial | Uso en este flujo |
| --- | --- | --- |
| M. León | `rfid-leon` | Asignar cama, programar cirugía, operar la simulación |
| A. Ruiz | `rfid-ruiz` | Operar la simulación |
| L. Castro | `rfid-castro` | Registro y egreso |
| J. Herrera | `rfid-herrera` | Avalar hospitalización |
| J. Ramírez | `rfid-ramirez` | Enfermería: llegada, tratamientos |
| Dra. Pérez | `rfid-perez` | Procedimiento, inicio y cierre de cirugía |
| Dr. Mejía | `rfid-mejia` | Inicio de cirugía en el recorrido de prueba |
| E. Lozano | `rfid-lozano` | Preparación, quirófano y recuperación |
| C. Díaz | `rfid-diaz` | Limpieza |

## Pruebas

Desde `backend`:

```text
.venv\Scripts\python.exe -m pytest tests/test_historia.py tests -q
```

`tests/test_historia.py` comprueba que el paciente nuevo deja tratamientos, procedimientos y eventos; que el PDF responde `application/pdf` y contiene el alias; y que una acción con `exige_rfid` se rechaza sin credencial y, con credencial válida, deja registrada la confirmación.
