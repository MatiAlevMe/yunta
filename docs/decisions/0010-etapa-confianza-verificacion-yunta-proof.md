# ADR 0010 — Autorización de la etapa de confianza, verificación, Yunta Proof y evaluación bilateral

- **Estado:** Aceptada el 2026-12-06 por la coordinación documental provisional (Matías), para
  **implementar y probar** la etapa con datos sintéticos. No activa proveedores externos de identidad ni
  habilita datos personales reales: esas puertas siguen abiertas y se resuelven en el momento.
- **Fecha:** 2026-12-06
- **Relación con ADRs previos:** precisa [ADR 0004](0004-alcance-ampliado-por-etapas.md) `D5`/`D6` y
  [ADR 0007](0007-extensiones-operacionales-por-bandera.md) para la etapa F09/F10/F13/F16. No altera el
  P0 del [ADR 0002](0002-seleccion-coordinacion-cuadrillas.md) ni la arquitectura del
  [ADR 0003](0003-arquitectura-mvp-cuadrillas.md).

## Contexto

El ADR 0004 dejó la confianza, la evaluación bilateral y Yunta Proof como hoja de ruta: funciones
`propuesta` que solo pasan a `autorizada`, `implementada` o `probada` con autorización por etapa. Hasta
ahora F09/F10/F13/F16 existen como propuesta en el slug `mvp-cuadrillas` y el código integrado es parcial:
evidencia y Proof viven en un adaptador, la evaluación cubre las dos direcciones pero no integra
propuestas del agente, y la sincronización offline solo admite llegadas.

El equipo pidió convertir esa etapa en un trabajo verificable. Para respetar el ADR 0004 `D5`/`D6`, la
etapa se autoriza **con puertas explícitas**: se implementa y prueba con datos sintéticos; cualquier dato
personal, verificación de identidad de proveedor o consulta normativa real exige revisión de privacidad y
legal y una autorización posterior. El slug de trabajo es `release-trust-proof`.

## Alternativas consideradas

| Alternativa | Motivo de rechazo o elección |
|---|---|
| Mantener la etapa como propuesta y no implementar | No avanza el pedido del equipo ni reduce la ambigüedad del código parcial existente |
| Implementar sin decisión y sin puertas | Contradice el ADR 0004 `D5`/`D6` y expondría funciones sensibles sin control |
| **Autorizar la etapa con puertas y datos sintéticos** | **Elegida**: permite implementar, probar y demostrar límites sin prometer verificación oficial |
| Activar Croma y un proveedor de identidad en la misma etapa | Requiere contrato, revisión legal y cobertura probada que hoy no existen (`B-123`) |

## Decisión

- **D1 · Se autoriza la etapa F09/F10/F13/F16 dentro del slug `release-trust-proof`.** El alcance son
  evidencia, confianza, Yunta Proof, evaluación bilateral y sincronización offline, sobre datos
  sintéticos y con la enumeración de evidencia separada por tipo (identidad, habilitaciones laborales,
  evidencia documental, competencias declaradas y respaldadas, historial operacional, evaluaciones
  bilaterales y evidencia normativa).
- **D2 · Cada evidencia distingue fuente, alcance, fecha, vigencia, procedencia, responsable,
  limitaciones e historial.** La evidencia normativa nunca equivale a verificación de identidad.
- **D3 · Croma sigue fail-closed y limitado a capacidades documentadas del proveedor.** El adaptador no
  inventa endpoints, registros ni certificaciones. `CROMA_ENABLED=false` se mantiene por defecto
  (ADR 0007).
- **D4 · Identidad queda en revisión manual y con acreditación externa pendiente.** Sin proveedor de
  identidad autorizado, el flujo de identidad usa revisión humana, marca `ACREDITACION_EXTERNA_PENDIENTE`
  y nunca se presenta como verificación oficial.
- **D5 · Yunta Proof solo existe sobre asignaciones confirmadas; la llegada no es jornada completada.**
  `VERIFIED_BILATERAL` exige llegada y salida válidas más dos confirmaciones de la misma versión que no
  queden invalidadas por un cambio material. Reutilizar un identificador de evento con otro payload es
  conflicto.
- **D6 · La evaluación bilateral se implementa en ambas direcciones con rectificación, retiro,
  apelación, versionado y denominadores verificables.** No se generan rankings públicos, penalizaciones
  automáticas, discriminación ni listas negras. Las propuestas estructuradas del agente se integran como
  propuesta que el propio actor confirma, nunca como respuesta persistida sin consentimiento.
- **D7 · La sincronización offline admite llegadas, salidas backend, idempotencia, orden causal,
  reintentos, conflictos, validación de reloj, sesiones expiradas y aislamiento.** El servidor conserva la
  autoridad final; no se confirman cupos ni validaciones definitivas sin conectividad.
- **D8 · Datos reales y verificaciones oficiales siguen bajo puerta.** Cargar datos personales, activar un
  proveedor de identidad, firmar convenio o hacer una consulta normativa real requiere autorización en el
  momento, además de revisión de privacidad y legal.

## Consecuencias

- El slug `release-trust-proof` implementa, prueba y documenta la etapa; su handoff es la fuente de verdad
  del avance.
- El código se mantiene offline, con datos sintéticos y sin dependencias externas nuevas; la migración de
  base de datos es aditiva y compatible con las anteriores.
- La etapa puede quedar `implementada` y `probada` en local sin quedar `autorizada` para datos reales.
- Al integrarse, actualizar `CHANGELOG.md`, `BACKLOG.md` y el handoff; la promoción a `main` sigue su
  propio flujo.
- Sigue pendiente la acreditación externa de identidad, la revisión legal de Croma y la activación de
  banderas (ADR 0007).

## Verificación

- `docs/README.md` y `docs/decisions/README.md` enlazan este ADR.
- El slug `release-trust-proof` existe con `PLAN.md` y `HANDOFF.md` y aparece en `docs/README.md`.
- Las pruebas registradas en el handoff muestran operación con datos sintéticos y banderas externas
  apagadas.

## Referencias

- [`0002-seleccion-coordinacion-cuadrillas.md`](0002-seleccion-coordinacion-cuadrillas.md)
- [`0003-arquitectura-mvp-cuadrillas.md`](0003-arquitectura-mvp-cuadrillas.md)
- [`0004-alcance-ampliado-por-etapas.md`](0004-alcance-ampliado-por-etapas.md)
- [`0007-extensiones-operacionales-por-bandera.md`](0007-extensiones-operacionales-por-bandera.md)
- `docs/archive/mvp-cuadrillas/features/09_Confianza_Croma.md`, `10_Evaluacion_Bilateral.md`,
  `13_Yunta_Proof.md`, `16_Offline_Sincronizacion.md`
