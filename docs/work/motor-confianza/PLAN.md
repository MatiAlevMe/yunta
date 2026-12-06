# PLAN - motor-confianza

**Slug:** `motor-confianza` · **Actualizado:** 2026-12-06  
**Repositorio:** Yunta · **Rama/base:** `feat/motor-confianza` desde `origin/develop`

## Objetivo

Diseñar e implementar un motor puro de confianza laboral que convierta evidencia autorizada y
hechos operacionales sinteticos en estados explicables, trazables y corregibles para F09 Confianza
Croma, F13 Yunta Proof, F10 Evaluacion Bidireccional y F03 Perfil Laboral.

El resultado verificable sera una propuesta inmutable con sujeto, estado, alcance, fuentes,
fechas, vencimientos, razones, nivel de evidencia y acciones de correccion o apelacion. No
emitira certificaciones oficiales, sellos legales ni decisiones automaticas de acceso laboral.

## Alcance

**Dentro**

- Paquete Python puro en `optimization/yunta_confianza/` y pruebas sinteticas en
  `optimization/tests/`.
- Contratos inmutables para `Evidence`, `Source`, `Verification`, `ProofSummary`, `Evaluation`,
  `Appeal` y `TrustCard`, con IDs tecnicos y sin datos personales reales.
- Prevalidacion documental F09 con estados `RECEIVED`, `IN_REVIEW`, `VERIFIED`, `EXPIRED`,
  `REJECTED`, `CORRECTION_REQUESTED` y `DISPUTED`.
- Procedencia por fuente, fecha de consulta, fecha de vigencia, alcance, version y evidencia
  autorizada. Una fuente ausente o vencida reduce el alcance y no se convierte en aprobacion.
- F13 con check-in, check-out, dos ACK de la misma version, disputa y resumen bilateral.
- F10 con hechos separados por item, no respuesta explicita, retiro, correccion y agregados con
  denominador. Muestras pequenas o disputadas se suprimen del agregado.
- F03 como perfil declarado y reutilizable por ID de evidencia. El motor no obtiene RUT,
  pasaporte, fotos, biometria, contactos ni documentos desde internet.
- Tarjeta de confianza bilateral explicable, correcciones y apelaciones con historial append-only
  en memoria para el futuro adaptador del backend.
- Determinismo, validacion independiente, expiracion, aislamiento por tenant y pruebas de
  propiedades sobre escenarios adversariales.

**Fuera**

- HTTP, FastAPI, DB, jobs, outbox, mensajeria, scraping, Firecrawl/Croma en red y proveedores
  externos.
- Datos reales, documentos, OCR, biometria, RUT, nombres, telefonos, direcciones o audios.
- Certificacion legal, habilitacion migratoria, cumplimiento oficial, listas negras o scoring
  punitivo.
- Reordenar candidatos F05, `OPTIMIZED_WAVES`, OR-Tools y cambios al motor matematico existente.
- Alterar cupos, confirmar jornadas, aceptar trabajadores o escribir estados del backend.

## Contexto tecnico

| Hecho | Evidencia |
|---|---|
| El P0 vigente trata confianza 09/10/13 como ampliacion fuera del corte | `docs/work/mvp-cuadrillas/backend/INTEGRACION_BACKEND.md` |
| F09 exige fuentes, fechas, correccion y no certificacion automatica | `docs/work/mvp-cuadrillas/features/09_Confianza_Croma.md` |
| F10 usa hechos posteriores, denominador, retiro y revision | `docs/work/mvp-cuadrillas/features/10_Evaluacion_Bilateral.md` |
| F13 exige llegada/salida validas y dos ACK de la misma version | `docs/work/mvp-cuadrillas/features/13_Yunta_Proof.md` |
| F03 define perfil declarado y disponibilidad desconocida | `docs/work/mvp-cuadrillas/features/03_Perfil_Laboral.md` |
| El repositorio ya tiene paquete puro en `optimization/` | `docs/PROJECT_CONTEXT.md`, `optimization/` |
| El backend es autoridad para persistencia y efectos | ADR 0003, integracion backend y H2/H3 existentes |

## Reconciliacion documental

| Fuente | Regla | Aplicacion en este slug |
|---|---|---|
| YOE/F05 | Propuestas matematicas puras y resultados explicables | Reusar contratos de identificacion de snapshot solo donde no contradiga confianza |
| F05 | Elegibilidad y objetivo de cupos | No modificar ni usar para puntuar personas. Solo Proof puede aportar hechos de jornada |
| 18/19 | Integracion por contratos y servicios del Core | Se entrega un puerto inmutable para un adaptador futuro |
| ADR 0003 | SQLite, backend como autoridad, sin promesas fuera del P0 | No se agregan dependencias ni persistencia |
| ADR 0004 | Features ampliadas viven como propuesta por etapas | Este slug es experimento puro hasta aprobacion de etapa y revision legal |

## Decisiones cerradas

1. Nombre del trabajo `motor-confianza` y features visibles F09, F13, F10 y F03.
2. Evidencia y estados son explicables, versionados y de alcance limitado.
3. Ninguna respuesta, ausencia o documento vencido crea una penalizacion automatica.
4. F13 es la unica fuente operacional de asistencia. F10 no duplica asistencia ni pago.
5. Las pruebas usan sujetos `W01`, contratistas `C01`, faenas `A/B` y fuentes sinteticas.

## Decisiones abiertas que requieren aprobacion

- Permiso para activar etapa de confianza fuera del P0 y revision legal/privacidad.
- Contrato definitivo con Croma, Firecrawl u otra fuente, incluyendo autenticacion, cache,
  retencion, jurisdiccion y limites de consulta. No se ejecuta red sin aprobacion.
- Ruta de paquete compartido y contrato backend. La propuesta actual conserva
  `optimization/yunta_confianza/`.
- OR-Tools, orden de objetivos y `OPTIMIZED_WAVES` quedan fuera y requieren sus propias decisiones.
- Politica de visibilidad de tarjetas, umbral minimo de muestra y duracion de apelaciones.

## Tareas

### T1 · Contratos de procedencia

- **Que:** Definir contratos inmutables para fuentes, evidencia, alcance, version y vencimiento.
- **Criterio:** Rechazar timestamps invalidos, IDs duplicados, fuentes sin fecha y evidencia sin sujeto.
- **Verificacion:** Casos validos, invalidos, determinismo y aislamiento por tenant.

### T2 · F09 Croma

- **Que:** Evaluar evidencia documental autorizada y producir estados con razones.
- **Criterio:** Vencimiento, fuente no disponible, correccion y apelacion nunca se convierten en VERIFIED.
- **Verificacion:** Matriz de estados y trazabilidad de fuente sin datos personales.

### T3 · F13 Proof

- **Que:** Validar check-in, check-out, resumen versionado y dos ACK bilaterales.
- **Criterio:** Duplicados son idempotentes, ACK de versiones distintas queda en disputa y no hay doble conteo.
- **Verificacion:** Secuencias normales, fuera de orden, duplicadas y disputadas.

### T4 · F10 Evaluacion Bidireccional

- **Que:** Generar hechos agregados con denominadores, retiro y correccion.
- **Criterio:** `NO_SE`, `NO_APLICA`, silencio, muestra pequena y disputa quedan fuera del calculo.
- **Verificacion:** Agregados pareados y ausencia de penalizacion por falta de respuesta.

### T5 · Tarjeta de confianza

- **Que:** Combinar F09, F13, F10 y F03 como vista explicable por alcance.
- **Criterio:** Cada afirmacion incluye evidencia y fecha. Campos faltantes aparecen como desconocidos.
- **Verificacion:** Reproduccion exacta desde los mismos contratos y ausencia de scoring oculto.

### T6 · Diagnosticos y demo

- **Que:** Exponer razones, vencimientos, correcciones, apelaciones y limites en una salida sintetica.
- **Criterio:** Salida serializable, estable y sin escritura ni red.
- **Verificacion:** Fixture end-to-end del paquete y validacion independiente.

### T7 · Handoff

- **Que:** Registrar comandos, versiones, resultados y contrato de adaptacion futura.
- **Criterio:** No afirmar integracion real ni fuentes oficiales no consultadas.
- **Verificacion:** Suite completa, diff limpio y archivos dentro de limites.

## Riesgos

| Riesgo | Impacto | Mitigacion |
|---|---|---|
| Confundir evidencia con certificacion | Danio legal y de confianza | Alcance explicito, estado y fuente obligatorios |
| Score punitivo por silencio o muestra pequena | Sesgo y exclusiones injustas | Denominadores, supresion y no penalizacion |
| Evidencia de otro tenant | Exposicion de datos | Validacion de tenant y sujeto en cada contrato |
| Fuente vencida presentada como vigente | Decisiones incorrectas | `expires_at`, consulta y estado explicitos |
| Correccion que borra historial | Perdida de trazabilidad | Versiones y eventos inmutables |
| Fixture confundido con validacion oficial | Demo enganosa | Etiqueta sintetica en toda salida |

## Propiedad y archivos

Este slug posee `docs/work/motor-confianza/`, `optimization/yunta_confianza/` y sus pruebas.
Quedan prohibidos `app/backend/`, `app/web/`, `voice/`, `docs/plans/`, `docs/decisions/`,
`docs/work/mvp-cuadrillas/` y los archivos del motor F05 salvo imports compatibles.

## Registro

La bitacora de publicaciones vive en `CHANGELOG.md`. Este plan solo define alcance y criterios.
