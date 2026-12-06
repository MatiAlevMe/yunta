# PLAN - what-if-descriptivo-economico

> Plan de F08 What-If prescriptivo y F14 What-If económico. No sustituye al plan del MVP ni al del motor F05.

**Slug:** `what-if-descriptivo-economico` · **Actualizado:** `2026-12-06`
**Repositorio:** Yunta · **Rama/base:** `feat/what-if-descriptivo-economico` desde `develop`

## Objetivo

Entregar un paquete Python puro que, sobre una copia inmutable de un snapshot F05, explique por qué una
faena no alcanza cobertura, simule intervenciones explícitas y recomiende alternativas factibles. Cada
resultado debe incluir baseline/propuesta, delta potencial, déficits, códigos de razón, supuestos,
`snapshot_hash`, estado del solver y cotas.

Extender el resultado con F14: cálculo monetario exacto y reproducible de contribución esperada, costo
incremental, beneficio neto, ROI, punto de equilibrio y sensibilidad, siempre rotulado como estimación
bajo supuestos y sin efectos operacionales.

## Alcance

**Dentro:**

- `optimization/yunta_what_if/` como adaptador de los contratos y `solve()` existentes en F05; no duplicar
  DTOs ni alterar `optimization/yunta_opt` salvo una interfaz mínima propuesta y justificada.
- Contratos inmutables para `ScenarioRequest`, cambios permitidos (P0: `ADD_PICKUP`), baseline, propuesta,
  déficits, afectados, razones, supuestos, expiración lógica y versión.
- Diagnóstico explicable separado: `missing_data`, `known_incompatible`, `eligible_not_selected`,
  `declined` y `pending_response`; no inferir causalidad desde silencio.
- Simulación contra copia del snapshot, hash de entrada y salida, determinismo, timeout etiquetado,
  `FEASIBLE`/cotas y comparación global y por faena.
- Recomendaciones ordenadas por cobertura factible primero; no ejecutar, reservar, convocar ni confirmar.
- Economía con enteros/`Decimal`, moneda única por comparación, costos separados, tasa de realización en
  puntos base, escenarios pesimista/base/optimista y estados `INCOMPLETE`/`ESTIMATED`.
- Pruebas unitarias y adversariales sintéticas W01...; CLI solo si ayuda a demostrar el flujo.

**Fuera:**

- HTTP, FastAPI, DB, eventos, outbox, red, proveedores, persistencia o cambios en `app/backend/`.
- `apply`, reservas, ofertas, mensajes, aceptación de trabajadores, pagos o autorización automática.
- OR-Tools y cualquier dependencia nueva sin autorización explícita.
- `OPTIMIZED_WAVES`, cambio de FIFO, optimización económica que sacrifique cobertura, seguridad o pago justo.
- Datos personales, RUT, contactos, documentos, audio y cifras reales no verificadas.
- Simulación de impacto F15 o integración de Croma; se dejan contratos de extensión, no implementaciones.

## Contexto que hay que leer

- `AGENTS.md`, `docs/README.md`, `docs/PROJECT_CONTEXT.md`, `docs/ROADMAP.md`.
- ADR 0002, 0003 y 0004; `docs/plans/2026-12-05-mvp-cuadrillas.md`.
- `docs/work/mvp-cuadrillas/features/00_LEEME.md`, `01_CONTRATOS_COMUNES.md`, `05_Optimizador_Multifaena.md`,
  `06_Cupos_Reservas_No_Viajes.md`, `07_Recuperacion_Continuidad.md`, `08_What_If_Prescriptivo.md`,
  `14_What_If_Economico.md`, `15_Simulacion_Impacto.md`, `17_INTEGRACION_Y_DEMO.md`.
- `docs/work/mvp-cuadrillas/backend/INTEGRACION_BACKEND.md` y `19_README_MAESTRO_BACKEND_CORE.md` si existe;
  los documentos de integración son propuestas de contrato, no autorización de conexión.

## Contexto técnico y reconciliación

| Fuente | Decisión aplicable a este slug |
|---|---|
| YOE/F05 | Reusar `solve`, snapshot y validator; objetivo lexicográfico de cobertura y restricciones; timeout/cota explícitos. |
| F08 | Simular en copia, soportar `ADD_PICKUP`, mostrar causas/afectados/supuestos y no mutar estado. |
| F14 | `d=C1-C0`; dinero exacto; margen neto declarado; ROI/equilibrio pueden ser N/A; sensibilidad condicionada. |
| Integración 18/19 | Exponer conceptualmente `ScenarioPort`/`EconomicsPort`; el backend conserva autoridad y versiona escenario. |
| ADR 0003 | P0 usa Python; SQLite/FastAPI pertenecen al backend, no a este paquete; no dependencias sin aprobación. |
| ADR 0004 | La feature es propuesta por etapas; no promueve F08/F14 al P0 ni habilita infraestructura. |

## Decisiones cerradas

1. El slug y la carpeta son independientes de `optimization-engine`, que pertenece a F05.
2. El cálculo What-If será puro y read-only; toda recomendación se etiqueta potencial.
3. `ADD_PICKUP` es el único cambio operativo de la primera entrega; cambios de horario/pago/cupos quedan
   validados como extensiones, no se simulan sin contrato explícito.
4. La economía no modifica el solver: consume el delta de cobertura y rechaza supuestos críticos ausentes.
5. Se usan datos sintéticos, IDs estables y biblioteca estándar.

## Decisiones abiertas (requieren aprobación)

- **OR-Tools:** recomendado mantener búsqueda exacta/backtracking determinista para el tamaño de demo;
  autorizar OR-Tools solo con versión fijada, lockfile y prueba de instalación.
- **Ruta:** recomendado `optimization/yunta_what_if/` reutilizando F05; alternativa es ampliar F05 con una
  interfaz compatible. No crear DTOs duplicados.
- **Orden de objetivos:** recomendado cobertura global → continuidad/recursos → preferencias → desempate;
  economía solo criterio informativo secundario.
- **OPTIMIZED_WAVES:** mantener desactivado; requiere ADR complementario.
- **Backend:** mantener desconectado en P0. La integración futura consumirá `ScenarioPort` y `EconomicsPort`
  tras aprobación, revalidación de snapshot y autorización humana.

## Tareas

### T1 · Contratos y validación de entrada

- **Qué:** definir requests/results inmutables, cambios permitidos, moneda, bps y estados.
- **Criterio de aceptación:** entradas inválidas se rechazan sin efectos y errores son deterministas.
- **Verificación:** pruebas de rangos, moneda, versión/hash y ausencia de defaults económicos inventados.

### T2 · Diagnóstico descriptivo

- **Qué:** derivar déficits por faena y clasificar razones sin doble conteo.
- **Criterio de aceptación:** distingue potencial, confirmado y faltante; conserva razones concurrentes.
- **Verificación:** fixture F05 y casos de datos incompletos, incompatibilidad, espera y declinación.

### T3 · Simulación prescriptiva

- **Qué:** copiar snapshot, aplicar `ADD_PICKUP` hipotético, ejecutar el mismo solver y producir hashes,
  cotas, afectados y delta global/por faena.
- **Criterio de aceptación:** baseline y propuesta usan reglas idénticas; snapshot original no cambia.
- **Verificación:** W01 mejora +1, W03 delta 0, transporte compartido, timeout y determinismo.

### T4 · Recomendador explicable

- **Qué:** comparar alternativas factibles y ordenar por cobertura, sin activar convocatorias.
- **Criterio de aceptación:** una opción dominada se explica; no se presenta óptimo económico.
- **Verificación:** empate estable, restricción de capacidad y no sacrificar otra faena.

### T5 · Economía exacta

- **Qué:** calcular contribución esperada, costo total, beneficio neto, ROI, equilibrio y sensibilidad.
- **Criterio de aceptación:** cubre costo cero, margen no positivo, delta cero/negativo, tasa fuera de rango,
  moneda incompatible y costo existente sin doble conteo.
- **Verificación:** EC01-EC12 de F14 con aritmética entera/`Decimal` y redondeo documentado.

### T6 · Pruebas de contrato y propiedades

- **Qué:** pruebas puras, exhaustivas en instancias pequeñas, aislamiento, stale conceptual y límites.
- **Criterio de aceptación:** `python -m pytest optimization/tests -q` pasa; ninguna prueba afirma integración real.
- **Verificación:** registrar versión Python, comando, salida, límites de escala y fallos sin maquillar.

### T7 · Handoff y preparación de integración

- **Qué:** documentar estado real, contratos consumibles, límites, archivos poseídos y siguiente acción.
- **Criterio de aceptación:** backend puede integrar mediante adaptador futuro sin copiar DTOs ni habilitar
  side effects.
- **Verificación:** revisión de diff, conteo de líneas y `git status` limpio antes de cada commit.

## Riesgos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Potencial confundido con jornada realizada | Sobrepromesa | Etiquetas visibles, separación `potential/expected/effective`, sin eventos reales. |
| Supuestos económicos incompletos | ROI engañoso | Estado `INCOMPLETE`, fuente y alcance obligatorios, N/A explícito. |
| Snapshot stale o cambios no soportados | Recomendación inválida | Hash/versiones, cambios permitidos cerrados y re-simulación futura. |
| Timeout/backtracking escala mal | Latencia | Límite documentado, estado FEASIBLE/cota y no afirmar optimalidad. |
| Doble conteo de razones/costos | Diagnóstico o beneficio inflado | Identificadores únicos, categorías separadas y pruebas EC09/W11. |
| Integración prematura | Mutación fuera de autoridad | Sin backend ni apply en este slug; adaptadores solo contractuales. |

## Archivos poseídos y prohibidos

**Poseídos:** `docs/work/what-if-descriptivo-economico/PLAN.md`, `HANDOFF.md`,
`optimization/yunta_what_if/`, pruebas específicas dentro de `optimization/tests/` y, si aplica, una fila
propia en `docs/README.md`.

**Prohibidos:** `docs/work/mvp-cuadrillas/` (incluido su PLAN/HANDOFF), `app/backend/`, `app/web/`, `voice/`,
`docs/plans/`, `docs/decisions/`, `optimization/yunta_opt/` sin una propuesta explícita de compatibilidad,
instaladores, secretos, datos personales y cualquier cambio de política FIFO.

## Registro

La bitácora de lo publicado vive en `CHANGELOG.md`; este plan solo fija alcance y criterios.
