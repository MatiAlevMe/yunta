# PLAN — optimization-engine

> **Archivado el 2026-12-06.** El motor puro quedó verificado; la integración de producto y la
> simulación F15 se retoman solo con autorización de etapa (B-119, B-121 en `BACKLOG.md`).

**Slug** `optimization-engine` · **Actualizado** 2026-12-06
**Repositorio** Yunta · **Rama/base** `feat/optimization-engine` desde `develop`

## Objetivo

Calcular y validar propuestas deterministas de cobertura residual en snapshots sintéticos. El fixture
F05 propone W03/W04 para A y W01/W02 para B, con cobertura óptima de 4/4 certificada por enumeración
independiente. What-If recomputa cobertura sobre una copia con cambios declarados.

## Alcance

**Dentro**

- Paquete Python estándar en `optimization/yunta_opt/` con contratos matemáticos internos, elegibilidad,
  snapshots inmutables, opciones, solver exacto, política, validación y diagnóstico.
- Una jornada operacional por lote y una propuesta por trabajador. Intervalos UTC semiabiertos,
  recursos compartidos, cupos residuales, compromisos fijos y conflictos explícitos.
- What-If de solo lectura, costo de oportunidad diagnóstico y benchmark estático sintético.

**Fuera**

- HTTP, persistencia, escrituras, ofertas, reservas, aceptaciones, mensajes y recuperación operativa.
- OR-Tools, dependencias nuevas, configuración de infraestructura, simulación dinámica F15, scoring,
  historial punitivo y métricas de jornadas efectivas.

## Contexto que hay que leer

- `AGENTS.md`, `docs/README.md`, `docs/PROJECT_CONTEXT.md`, `docs/ROADMAP.md`.
- ADR 0002/0003, ADR 0004 si aparece y especificación aprobada `docs/plans/2026-12-05-mvp-cuadrillas.md`.
- Propuestas 00, 01, F05–F08, F15, 17 y YOE v1.0 en `docs/work/mvp-cuadrillas/features/`.
- Propuestas 18 y 19 en la base inicial `9d9696f`, fusionadas en
  `docs/work/mvp-cuadrillas/backend/INTEGRACION_BACKEND.md`.

## Contexto técnico

| Hecho | Evidencia |
|---|---|
| Propuestas reubicadas al slug coordinador | ADR 0004 D3 y árbol de `develop`; la ruta anterior existía en la base inicial |
| Backend mínimo | `app/backend/yunta/main.py` expone salud; `db.py` registra arranques en SQLite; no hay contrato importable del optimizador |
| Voz separada | `voice/` tiene router, esquemas y proveedor propios |
| Python y herramientas | `requirements.txt` lista pytest; el Python predeterminado 3.10.11 carece del módulo |

### Matriz de reconciliación

| Tema | YOE v1.0 | F05 y adyacentes | Propuestas 18/19 | ADR 0003 / 0004 | Aplicación en este slug |
|---|---|---|---|---|---|
| Autoridad | Compromisos fijados; propone commit transaccional afuera | F06/F07 prevén reserva con cupo y reemplazo | D1–D4; núcleo escritor único, oferta sin reserva | 0003 regula cupos; 0004 preserva el P0 | Compromisos fijos de lectura; una reserva vigente solo como prueba matemática sintética de YOE T05 |
| Algoritmo | CP-SAT, restricciones globales, solución exacta | Admite backtracking pequeño | 18 admite exacto pequeño, OR-Tools sujeto a aprobación | 0003 no aprueba OR-Tools | Ramificación y acotación exacta con presupuesto de tiempo |
| Objetivos | Cobertura, déficit residual relativo, preferencia, espera, traslado, estabilidad, continuidad, IDs | Cobertura, preferencias/oportunidad, continuidad/traslado; espera al desempatar | 18 orden alternativo; 19 describe el puerto | 0003 y 0004 fijan FIFO operativo | Orden matemático YOE como política experimental; continuidad voluntaria declarada |
| Contrato | Campos matemáticos y rutas candidatas | `solve(input)` puro y `validate_solution` | 18 define precedencia de API; 19 bosqueja DTO y puerto | 0003 usa OpenAPI del backend | Modelos mínimos internos; futuro adaptador mapea al contrato acordado en 18 |
| Convocatoria | Horizonte rodante y diagnóstico | F06/F07 controlan ofertas y recuperación | 18 requiere ADR para `OPTIMIZED_WAVES`; 19 conserva FIFO | D1 difusión; D2 FIFO | Diagnóstico prescriptivo y benchmark |
| What-If | Copia, recursos explícitos, resolver nuevamente | F08 contempla aplicar con autorización | 18 simula y condiciona apply a revisión y versión | 0004 D2/D7 mantiene P0 y permite presentarlo como capacidad prescriptiva | Contrafactual local sin apply |
| Evidencia | Óptimo estático, luego comparación B0/B1/B2 | F15 exige mundos y recursos equivalentes | 18/19 sitúan simulación fuera de operación | Plan MVP excluye B0/B1/B2 | Fixture sintético y oráculo exhaustivo; sin inferencia de impacto |
| Ubicación | `optimization/` | Misma raíz | 18/19 proponen puerto bajo `app/backend/yunta/` | 0004 D3 reubica los documentos; D2 exige aprobación por etapa para ampliar el producto | Paquete experimental aislado en la raíz |

## Decisiones cerradas

1. ADR 0002/0003/0004 y plan MVP son vinculantes para operación. La integración fusionada prevalece
   para el futuro contrato API; YOE prevalece para la matemática. El motor usa modelos internos en memoria.
2. Versionar la política experimental y canonizar hash y empates. Al agotar el presupuesto,
   reportar el mejor plan factible, las cotas y el prefijo de objetivos certificados.
   `forced` pertenece al diagnóstico.
3. Trabajar con IDs opacos y datos sintéticos. La cobertura es potencial. Para la demo, la preferencia
   ausente usa el punto medio 50, la espera se acota a 7 días y el traslado usa un valor neutral común
   cuando falta algún dato en el lote. La continuidad refleja una preferencia voluntaria declarada.

## Decisiones abiertas

| Decisión | Aprobación requerida | Estado durante BUILD aislado |
|---|---|---|
| OR-Tools | Equipo y autorización explícita de instalación; versión exacta, lockfile, prueba real | Biblioteca estándar |
| Futuras reubicaciones del paquete documental | Dueño del paquete e integrador | Ruta actual resuelta por ADR 0004 D3; ratificación del equipo pendiente en T0 |
| Orden de objetivos operacional | Equipo e integrador, con alcance y versión de política | Orden recomendado de YOE para experimento |
| `OPTIMIZED_WAVES` | ADR complementario que cambie D1; D2 requiere decisión propia | Baseline FIFO vigente |
| Conexión con backend | Autorización de etapa según ADR 0004; dueño del Core e integrador, reconciliar contrato fusionado y probar obsolescencia | Paquete puro en raíz |

## Tareas

| Tarea | Qué y cómo | Criterio de aceptación y verificación |
|---|---|---|
| T1 | Contratos, snapshot UTC, hash canónico y residual de cupos/asientos | Completada; negativos, duplicados, referencias y tiempos inválidos cubiertos |
| T2 | Construir opciones de candidatos declarados y explicar descartes | Completada; habilidades, disponibilidad, recursos y motivos verificables |
| T3 | Acotar ramas por trabajador, faena, recurso y objetivos lexicográficos | Completada; F05 4/4, oráculo hasta 16 opciones y casos de mayor tamaño |
| T4 | Validador separado y diagnóstico por opción forzada | Completada; planes manipulados rechazados y delta condicionado a cotas certificadas |
| T5 | What-If con recursos y alternativas explícitas | Completada; mismo `solve`, copia inmutable y pruebas T16/T17 |
| T6 | Ejecutar pruebas, registrar límites, completar handoff e indexar | Completada; 27 pruebas pasadas, handoff actualizado e índice publicado |

### Trabajo posterior autorizado por etapa

- Adaptar `Plan` y `Snapshot` al puerto del Core cuando exista autorización de integración.
- Implementar simulación dinámica F15 con políticas B0/B1/B2 y semillas reproducibles.
- Medir escala con escenarios declarados y registrar resultados sin presentar fixtures como impacto real.

## Propiedad de archivos

- `optimization/` y `docs/work/optimization-engine/`.
- Una fila propia en `docs/README.md`.
- Fuera de escritura: `app/backend/`, `app/web/`, `voice/`, `docs/plans/`, `docs/decisions/`,
  `docs/work/mvp-cuadrillas/`, paquete de propuestas y cualquier manifiesto compartido.

## Riesgos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Búsqueda exponencial en el peor caso | Tiempo y memoria al crecer el lote | Presupuesto configurable, poda, cotas de ramas y estado `FEASIBLE/TIMEOUT` |
| Divergencia YOE/Core | Interpretación incorrecta de estados, objetivos o métricas | Política explícita, frontera interna y ADR como autoridad operativa |
| Snapshot obsoleto | Propuesta no aplicable a estado nuevo | Hash reproducible; futura revalidación corresponde al Core |
| Interpretación del fixture como impacto | Afirmación sin evidencia | Cobertura potencial sintética y oráculo independiente |

## Registro

La bitácora de lo publicado vive en `CHANGELOG.md`.
