# ADR 0001 — Monolito modular

- **Estado:** aceptada
- **Fecha:** 2026-12-12

## Contexto

Medihelp tiene tres sistemas (control, estación, inteligencia) que comparten un núcleo de eventos y gemelos. La clínica lo opera en su propio centro de datos, con un equipo pequeño, y la fase 1 agrega la medición del recorrido del paciente. Las reglas de negocio cambian con cada fase: hitos nuevos, alertas nuevas, adaptadores nuevos.

Había dos opciones:

- **Microservicios:** un servicio por sistema. Escala por separado, pero exige red entre servicios, transacciones distribuidas y varios despliegues para un equipo pequeño.
- **Monolito sin fronteras:** simple de desplegar, pero cada fase acopla más el núcleo con quien lo lee.

## Decisión

Un **monolito modular**:

- un solo proceso, una imagen (`backend/Dockerfile`) y una base de datos;
- módulos por responsabilidad dentro de `backend/medihelp/`, ordenados en capas;
- dependencias que solo bajan de capa, comprobadas por `backend/tests/test_arquitectura.py`;
- solo el `nucleo` cambia el estado; el resto pide por `ciclo.ejecutar` con una `SolicitudAccion`.

El mapa completo está en [docs/arquitectura/monolito-modular.md](../arquitectura/monolito-modular.md).

## Consecuencias

- Una solicitud es una transacción local: el evento, el hito y el tramo del reporte quedan juntos o no quedan.
- Agregar una capacidad no toca el núcleo más allá de sus reglas. El recorrido del paciente lo demuestra: es un módulo nuevo que reacciona al evento aplicado.
- Una dependencia que sube de capa rompe la integración continua. Las excepciones son explícitas, tienen motivo y salida prevista, y la prueba exige borrarlas cuando dejan de hacer falta.
- Si más adelante un módulo necesita escalar solo (por ejemplo, `inteligencia`), su frontera ya está definida para extraerlo.
- Todo el motor se despliega junto: un error grave en un módulo afecta al proceso completo.
