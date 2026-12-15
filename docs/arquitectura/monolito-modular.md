# Medihelp como monolito modular

Medihelp se despliega como **un solo motor**: un proceso de Python (FastAPI), una imagen (`backend/Dockerfile`) y una base de datos. Por dentro está partido en **módulos con una responsabilidad cada uno**. Cada módulo publica una interfaz y sus dependencias solo bajan de capa. La decisión está en [ADR 0001](../adr/0001-monolito-modular.md).

Esta arquitectura no es solo una intención. La prueba [`backend/tests/test_arquitectura.py`](../../backend/tests/test_arquitectura.py) lee los `import` del código y **falla si un módulo depende de otro que no le corresponde**.

## Un despliegue, varios módulos

| Monolito | Modular |
| --- | --- |
| Un proceso: `uvicorn medihelp.api.main:app` | Módulos dentro de `backend/medihelp/`, incluida la historia del paciente |
| Una imagen: `backend/Dockerfile` | Cada módulo declara en su `__init__.py` su responsabilidad, qué publica y qué consume |
| Una base: SQLite o PostgreSQL | Cada módulo es dueño de sus tablas: `nucleo` de eventos y gemelos, `recorrido` de hitos, `reporte` de tramos |
| Las llamadas entre módulos son llamadas de función, sin red | Los módulos se hablan con contratos con nombre (`contratos/`) y por el ciclo de la solicitud (`ciclo.py`) |
| Una transacción por solicitud | Solo el `nucleo` cambia el estado de un gemelo |

## Capas

Un módulo puede importar módulos de capas **menores**. La capa 0 es transversal.

```mermaid
flowchart TD
  api["9 · api<br/>composición HTTP"]
  sim["8 · simulacion<br/>jornada sintética"]
  torre["7 · torre<br/>control del turno"]
  est["7 · estacion<br/>punto de atención"]
  con["6 · conexion<br/>AS/400, DB2, BLE, RFID"]
  int["6 · inteligencia<br/>predicción y recomendación"]
  ciclo["5 · ciclo<br/>una solicitud de punta a punta"]
  adm["5 · institucion.admin<br/>administración"]
  rep["4 · reporte<br/>reporte vivo"]
  rec["4 · recorrido<br/>hitos y tiempos del paciente"]
  idn["3 · identidad<br/>permiso efectivo"]
  nuc["2 · nucleo<br/>evento y gemelo"]
  inst["1 · institucion<br/>configuración vigente"]
  base["0 · transversal<br/>contratos, db, reloj, tiempo, errores, ids, credenciales, publicacion"]

  api --> sim --> con
  api --> torre
  api --> est
  torre --> int
  con --> ciclo
  int --> ciclo
  ciclo --> idn
  ciclo --> rec
  ciclo --> rep
  adm --> idn
  idn --> nuc
  rec --> nuc
  nuc --> inst
  inst --> base
```

El diagrama muestra las dependencias principales. La lista completa está en `CAPAS` dentro de la prueba.

## Módulos

| Capa | Módulo | Responsabilidad | Publica | Consume |
| --- | --- | --- | --- | --- |
| 0 | `contratos`, `db`, `reloj`, `tiempo`, `errores`, `ids`, `credenciales`, `publicacion` | Lo transversal: objetos con nombre, persistencia, hora de la jornada | `SolicitudAccion`, `PermisoEfectivo`, `HechoExterno`, `Base`, `Reloj` | Nada del paquete |
| 1 | `institucion` (modelos) | Configuración vigente del hospital | Recursos, personas, responsabilidades, estados, transiciones | Transversal |
| 2 | `nucleo` | Graba el evento y mueve el gemelo. Es el único que cambia el estado | `Evento`, `GemeloEstado`, `Episodio`, `aplicar()`, reglas | `institucion` |
| 3 | `identidad` | Si esta persona puede hacer esta acción ahora | `evaluar()` → `PermisoEfectivo` | `institucion`, `nucleo` |
| 4 | `reporte` | Reporte vivo del episodio | `Tramo`, `agregar()`, `leer()` | Transversal |
| 4 | `recorrido` | Tiempos del paciente de portería a salida | `HitoEpisodio`, `recorrido()`, `anotar_hito()` | `nucleo`, `institucion` |
| 5 | `ciclo` | Una solicitud: permiso → núcleo → hito → reporte → aviso | `ejecutar()` | `identidad`, `nucleo`, `recorrido`, `reporte` |
| 5 | `historia` | Tratamientos, procedimientos, gemelo del paciente e historia en PDF | `ficha_paciente()`, `historia_pdf()`, `asegurar_historia()` | `institucion`, `nucleo`, `recorrido`, `reporte` |
| 5 | `institucion` (servicio, semilla) | Administración: personas, delegaciones, RFID por acción, umbrales | `crear_persona()`, `configurar_accion()`, `configurar_parametro()` | `identidad`, `nucleo`, `recorrido` |
| 6 | `conexion` | Traduce los sistemas que el hospital ya tiene | `incorporar()` | `ciclo` |
| 6 | `inteligencia` | Estima y recomienda. No escribe gemelos | `recalcular()`, `decidir()` | `ciclo`, `nucleo` en lectura |
| 7 | `torre` | Resumen del turno, plano y alertas | `resumen()`, `plano()` | `nucleo`, `inteligencia`, `recorrido` |
| 7 | `estacion` | Identificación y acciones del puesto | `identificar()` | `institucion`, `nucleo` |
| 8 | `simulacion` | Jornada sintética por la misma entrada que producción | `correr_jornada()`, `correr_recorridos()` | `conexion`, `ciclo`, `inteligencia` |
| 9 | `api` | Monta los módulos en HTTP | `/api/*` | Todos, por su servicio |

## Reglas

1. **Las dependencias bajan de capa.** Un módulo no importa a otro de su misma capa ni de una superior. La capa 0 puede usarse entre sí.
2. **Solo el núcleo cambia el estado.** Torre, estación, inteligencia y simulación piden: arman una `SolicitudAccion` y la pasan por `ciclo.ejecutar`.
3. **El núcleo no conoce a quien lo lee.** `reporte` y `recorrido` reaccionan al evento aplicado desde `ciclo`. Por eso, cuando se agregó el recorrido del paciente, el núcleo solo ganó acciones y transiciones en `nucleo/reglas.py`.
4. **Cada módulo dice qué publica y qué consume** en el docstring de su `__init__.py`. La prueba lo exige.

## Cómo se comprueba

```text
cd backend
.venv\Scripts\python.exe -m pytest tests/test_arquitectura.py -v
```

| Prueba | Qué garantiza |
| --- | --- |
| `test_cada_modulo_tiene_capa` | Un módulo nuevo no entra sin ubicarlo en la arquitectura |
| `test_las_dependencias_solo_bajan_de_capa` | Ningún `import` sube de capa, salvo las excepciones escritas |
| `test_las_excepciones_siguen_vigentes` | Una excepción que ya no hace falta se tiene que borrar |
| `test_el_nucleo_no_depende_de_quien_lo_lee` | El núcleo no importa reporte, recorrido, torre, estación, simulación, API ni ciclo |
| `test_cada_modulo_declara_su_responsabilidad` | Cada `__init__.py` tiene responsabilidad, «Publica» y «Consume» |

Se comprobó que la prueba falla de verdad: con un `from medihelp.torre import servicio` agregado dentro de `nucleo/motor.py`, falla con el mensaje `nucleo (capa 2) importa torre (capa 7)`.

## Excepciones conocidas

Son deuda técnica escrita, con su salida prevista. Ya existían antes de la fase 1.

| Archivo | Importa | Por qué | Salida |
| --- | --- | --- | --- |
| `db.py` | todos los `modelos` | Registra las tablas para `create_all` | Es composición técnica; se mantiene |
| `nucleo/acciones.py` | `conexion.modelos` | El censo y el aviso BLE dejan un conflicto sin mover el gemelo | Que el adaptador escriba el conflicto antes de llamar al núcleo |
| `nucleo/acciones.py` | `inteligencia.modelos` | El egreso anota la estancia real junto a las predicciones | Que inteligencia lea el evento de egreso |
| `institucion/semilla.py` | `inteligencia.modelos` | La semilla de demostración registra el modelo de estancia | Sembrar el modelo desde inteligencia |
| `ciclo.py` | `historia` | Tras aplicar una acción, el ciclo actualiza el gemelo del paciente | Que historia reaccione al evento aplicado, como el reporte |

Durante la fase 1 se quitaron dos dependencias que subían de capa: `nucleo → recorrido`, porque el hito repetido ahora lo rechaza `ciclo`, y `recorrido → institucion.servicio`, porque los umbrales ahora se administran en `institucion`.

## Si un módulo tuviera que salir

Como las dependencias son explícitas y bajan de capa, extraer un módulo es acotado. Por ejemplo, `inteligencia` ya habla con el resto por `ciclo.ejecutar` y por lecturas del núcleo. Para correrla aparte bastaría con cambiar esas llamadas por la API y una cola. Mientras no haga falta escalar por separado, un solo despliegue es más simple de operar en el centro de datos del hospital.
