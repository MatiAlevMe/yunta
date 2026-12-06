# PLAN - what-if-descriptivo-economico

> **Archivado el 2026-12-06.** Paquete puro F08/F14 verificado; la integración al Core se retoma solo
> con contrato transaccional aprobado (B-122 en `BACKLOG.md`).
>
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
- Diagnóstico por faena que combine elegibilidad, competencia entre opciones y respuestas explícitas
  del dato operacional, cuando el llamador las proporcione.
- Simulación contra copia del snapshot, hash de entrada y salida, determinismo, timeout etiquetado,
  `FEASIBLE`/cotas y comparación global y por faena.
- Recomendaciones por mejora global comprobable, con impacto por faena y comparación económica opcional.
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
- `docs/work/mvp-cuadrillas/features/Yunta_Optimization_Engine_Especificacion_v1.0.md`, en particular §8.
- `docs/work/mvp-cuadrillas/backend/INTEGRACION_BACKEND.md`, consolidado de las propuestas 18/19.

## Contexto técnico y reconciliación

| Fuente | Decisión aplicable a este slug |
|---|---|
| YOE/F05 | Reusar `solve`, snapshot y validator; objetivo lexicográfico de cobertura y restricciones; timeout/cota explícitos. |
| F08 | Simular en copia, soportar `ADD_PICKUP`, mostrar causas/afectados/supuestos y no mutar estado. |
| F14 | `d=C1-C0`; dinero exacto; margen neto declarado; ROI/equilibrio pueden ser N/A; sensibilidad condicionada. |
| Integración 18/19 | Exponer conceptualmente `ScenarioPort`/`EconomicsPort`; el backend conserva autoridad y versiona escenario. |
| ADR 0003 | P0 usa Python; SQLite/FastAPI pertenecen al backend, no a este paquete; no dependencias sin aprobación. |
| ADR 0004 | La feature es propuesta por etapas; no promueve F08/F14 al P0 ni habilita infraestructura. |

## Diseño que BUILD debe verificar

### Frontera de integración

| Entrada pública | Entrada y salida esperadas |
|---|---|
| `simulate()` · F08 | Snapshot F05 completo de un tenant, versión y hash esperados, evidencia operacional opcional y alternativas explícitas. Devuelve referencia versionada de corrida, baseline y alternativas, con diagnóstico, diferencias y evidencia del solver. |
| `evaluate()` · F14 | Resultado F08, referencia exacta de alternativa y supuestos. Devuelve métricas con unidades, sensibilidad y estado. Rechaza referencias cruzadas y utiliza el delta de F08 como fuente de cobertura. |
| Prueba de contrato | Llamador simulado fuera del paquete, DTO F05 canónico, solicitudes reproducibles y salida JSON documentada con ejemplos válidos e inválidos. Verificar importación y uso con solo biblioteca estándar. |

El Core actual expone `OptimizerPort.propose` y su registro de capacidades todavía carece de
`ScenarioPort` y `EconomicsPort`. BUILD entregará el mapeo campo a campo desde la propuesta de integración
y un ejemplo que cualquier futuro adaptador pueda ejecutar. El Core proveerá tenant autenticado, lectura
consistente, proyección de respuestas y clasificación de compromisos. El adaptador futuro traducirá DTOs
y errores. El módulo reutilizará `Snapshot`, `Candidate`, `Resource`, `Commitment` y `Plan` de F05.

La respuesta queda ligada a tenant, revisión/hash base, versión del contrato, configuración de cálculo e
identidad de la intervención. Distinguir hash del snapshot cambiado de la referencia de la corrida.
Separar entrada inválida, versión obsoleta, presupuesto agotado y estimación incompleta. La ventana de
vigencia usa tiempo explícito del llamador. La salida estándar es agregada. La exposición de IDs de afectados
requiere contexto de autorización del futuro adaptador.

### Cobertura, diagnóstico y recomendación

1. Resolver el horizonte multifaena una vez como baseline. F05 informa propuestas adicionales. Por faena
   mostrar demanda evaluable, confirmados, reservas vigentes y propuestas por separado. Mostrar también el
   déficit físico después de ocupación y propuestas y distinguirlo del faltante de confirmación. Cuando F05
   solo aporte compromisos agregados, mostrar esa cifra y marcar la clasificación como desconocida.
   Conciliar evidencia opcional por ID y tratar aparte faenas cerradas o fuera del horizonte.
2. Construir el diagnóstico por par trabajador/faena a partir de opciones evaluadas por F05. Conservar
   motivos solapados y contar cada par una sola vez en totales. Separar información faltante, incompatibilidad
   conocida y elegibles no seleccionados. Mostrar declinación o respuesta pendiente únicamente con un hecho
   explícito del snapshot operacional. Ausencia de opciones o evidencia insuficiente se informa como tal.
   Las razones describen restricciones observadas. La hipótesis causal se prueba con el contrafactual.
3. Compilar `ADD_PICKUP` con itinerarios completos y candidatos declarados por el llamador. Validar
   ventanas de ida/retorno, referencia de recurso, capacidad física y conflictos explícitos. Una parada en
   un viaje compartido reutiliza su recurso y sus asientos. Un viaje adicional requiere capacidad declarada.
   Si el cambio retrasa un itinerario, el bundle tiene que declarar las opciones reemplazadas y todos los
   itinerarios afectados, con sus conflictos. Rechazar cambios que alteren compromisos fijos o que el
   contrato no pueda representar. Conservar demanda, horizonte, restricciones y política F05. Probar
   bundles en conjunto para capturar competencia por personas y recursos.
4. Resolver y verificar propuestas con el validador independiente de F05. Reportar incumbentes, etapas,
   cotas y diferencias por faena. El delta global exacto exige cotas de cobertura cerradas en los dos casos.
   Si quedan abiertas, usar `[L_alt − U_base, U_alt − L_base]` y marcar indeterminado cuando falte una
   solución válida. Los deltas por faena describen los planes mostrados y pueden variar con el desempate.
   Un presupuesto global explícito limita el lote y cada solve recibe el tiempo restante. Señalar las
   alternativas sin evaluar y documentar por separado el costo de validar y preparar snapshots.
5. Incluir «no actuar» y rankear por mejora global demostrable. Exponer cualquier pérdida local y exigir
   decisión humana para ese tradeoff. Un delta positivo exacto solo habilita recomendación operativa
   cuando la alternativa respeta todas las restricciones observables y el impacto local está a la vista.
   Un intervalo cuyo mínimo sea positivo muestra mejora garantizada dentro del modelo, con ranking
   provisional. Si incluye cero, la mejora queda sin demostrar. Mostrar costos conocidos como desempate
   comparable y etiquetar costo desconocido. Un supuesto económico nunca cambia las asignaciones F05.

### Economía verificable

Para cada tasa declarada en puntos base, calcular jornadas esperadas `d × q`, contribución `d × q × m`
y neto `d × q × m − c_acción − c_existentes`. Retener precisión racional en todo cálculo y redondear
solo la salida monetaria al entero menor más cercano, con empates alejándose de cero. Mostrar ROI
cuando el costo total sea positivo, costo por jornada cuando las jornadas esperadas sean positivas y
equilibrio con margen positivo. Distinguir tasa de equilibrio superior a 100%, pérdida potencial,
ausencia de datos y costos cero. Documentar ambos componentes de costo y el alcance del margen para
evitar contar remuneraciones dos veces.

Los escenarios de sensibilidad usan tasas declaradas y muestran los extremos en orden de valor calculado
cuando margen o delta inviertan el efecto. Si la cobertura es un intervalo y existen supuestos completos,
propagar ambos extremos al beneficio y marcar resultado condicionado. Omitir métricas puntuales que
dependan de un delta indeterminado. La comparación económica exige misma moneda, horizonte, cohorte,
baseline y alcance de costos. La primera versión usa contribución homogénea declarada. Una redistribución
por faena con márgenes distintos queda visible como limitación de ese modelo.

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
- **Orden de objetivos:** conservar exactamente el orden codificado y probado en la política F05. Cualquier
  reordenamiento requiere acuerdo con su responsable. El ranking de intervenciones es externo al solver.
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
- **Verificación:** F08 W01/W02/W03/W04/W08, mejora +1 sin pérdida en A, parada sin efecto, ruta que
  empeora cobertura, recurso compartido, tiempo agotado y determinismo con presupuesto suficiente.

### T4 · Recomendador explicable

- **Qué:** comparar alternativas factibles y ordenar por cobertura, sin activar convocatorias.
- **Criterio de aceptación:** una opción dominada se explica; no se presenta óptimo económico.
- **Verificación:** empate estable, alternativa con ganancia local y pérdida global, costo desconocido,
  acciones solapadas y caso donde el intervalo cruza cero.

### T5 · Economía exacta

- **Qué:** calcular contribución esperada, costo total, beneficio neto, ROI, equilibrio y sensibilidad.
- **Criterio de aceptación:** cubre costo cero, margen no positivo, delta cero/negativo, tasa fuera de rango,
  moneda incompatible y costo existente sin doble conteo.
- **Verificación:** EC01-EC12 de F14 con aritmética entera/`Decimal` y redondeo documentado.

### T6 · Pruebas de contrato y propiedades

- **Qué:** pruebas puras, exhaustivas en instancias pequeñas, aislamiento, stale conceptual y límites.
- **Criterio de aceptación:** `python -m pytest optimization/tests -q` pasa; ninguna prueba afirma integración real.
- **Verificación:** usar enumeración independiente para ≤16 opciones y comprobar cobertura, cotas de
  delta y capacidad en YOE T16/T17. Correr también regresión F05 para T01–T15 aplicables.
  Registrar intérprete, comando, salida, cantidad de escenarios reproducibles y tamaño ejecutado.

### T7 · Handoff y preparación de integración

- **Qué:** documentar estado real, contratos consumibles, límites, archivos poseídos y siguiente acción.
- **Criterio de aceptación:** backend puede integrar mediante adaptador futuro sin copiar DTOs ni habilitar
  side effects.
- **Verificación:** fixture consume el contrato público, serializa respuesta real y verifica obsolescencia,
  aislamiento, versiones incompatibles y ausencia de mutación. Registrar como pendientes los casos
  de aplicación, autorización real, persistencia, UI y canal. Actualizar el índice en commit separado.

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
