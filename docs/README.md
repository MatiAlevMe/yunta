# docs/ — mapa documental

Yunta es una base de investigación y experimentación. La documentación distingue reglas, conocimiento
durable, decisiones, procedimientos y trabajo activo.

| Carpeta / archivo | Qué contiene | Se lee… | Se actualiza |
|---|---|---|---|
| [`PROJECT_CONTEXT.md`](PROJECT_CONTEXT.md) | Propósito, límites y decisiones estables | al comenzar | cuando cambia el contrato |
| [`ROADMAP.md`](ROADMAP.md) | Fases y criterios de cierre | al planificar | al cerrar una fase |
| [`decisions/`](decisions/) | ADR con contexto, alternativas y consecuencias | al revisar una decisión | al decidir |
| [`knowledge/`](knowledge/) | Investigación durable y reusable | al comparar o construir | cuando cambia la evidencia |
| [`guides/`](guides/) | Validación, demo y procedimientos | al ejecutar | cuando cambia el procedimiento |
| [`plans/`](plans/) | Especificaciones aprobadas | al implementar | solo con autorización |
| [`work/`](work/) | `PLAN.md` y `HANDOFF.md` obligatorios por slug; puede haber varios activos | solo el slug correspondiente | cada sesión |
| [`templates/`](templates/) | Plantillas de plan, handoff y sesión | al crear un documento | rara vez |
| [`archive/`](archive/) | Trabajo cerrado y congelado | solo para antecedentes | nunca |

## Naturaleza de los documentos

| Documento | Naturaleza | Se actualiza |
|---|---|---|
| `AGENTS.md` | Evergreen | reglas, estructura y comandos |
| `README.md` | Evergreen | uso y entrada humana |
| `PROJECT_CONTEXT.md` | Evergreen | arquitectura y contrato |
| `ROADMAP.md` | Evergreen | fases, no progreso |
| `decisions/` | Estable | cuando se toma una decisión |
| `knowledge/` | Durable | cuando cambia la evidencia |
| `guides/` | Vivo | cuando cambia el procedimiento |
| `plans/` | Aprobado | solo con autorización |
| `work/<slug>/PLAN.md` | Estable por slug (≤300 líneas) | cuando cambia el alcance |
| `work/<slug>/HANDOFF.md` | Estado (≤175 líneas) | cada sesión |
| `CHANGELOG.md` | Histórico | al publicar |
| `BACKLOG.md` | Deuda | al abrir o cerrar un ítem |
| `archive/` | Congelado | nunca |

## Trabajos activos

### Estado verificado de `develop` (2026-12-06)

El Pasaporte Laboral está integrado en `develop` y accesible desde WORKER y CONTRACTOR autorizado. Proof
aplica tenant, rol y participación; las evaluaciones requieren cierre Proof; la disponibilidad semanal se
renueva al construir snapshots; los enlaces compartidos respetan tenant, expiración y revocación. El
Pasaporte Inteligente con Mistral se validó live: **61/61 casos, F1 1.00, Playwright 9/9**. Verificación
del release: **300+ pruebas backend**, **77 optimización + 29 subtests**, migración **011**, typecheck/build
web, Docker y Playwright aprobados. Las deudas abiertas viven en `BACKLOG.md`.

Pueden coexistir varios slugs, uno por flujo de trabajo independiente. No hay un “slug activo único”:
cada uno tiene responsable de rol, alcance y `HANDOFF.md` propios. Este índice debe listarlos todos y
retirar los que se archiven.

**El MVP está archivado; queda un slug activo de release de backend.**

| Slug | Objetivo | Responsable | Estado |
|---|---|---|---|
| [backend-final-release](work/backend-final-release/) | Transporte, Proof, dashboard, persistencia y regresión de motores y proveedores | Backend, OR y QA | Candidato local. Validación externa pendiente según el handoff. |
| [release-core-or](work/release-core-or/) | Core transaccional, F05/F07/F08/F14/F15 y contratos comunes | Backend e investigación de operaciones | Integración de backend en `develop` validada en Docker y Playwright. Límites en el HANDOFF. |
| [`work/mvp-cuadrillas/`](work/mvp-cuadrillas/) | Implementar MVP, prototipo, demo, pitch y despliegue de coordinación de cupos | Coordinación documental provisional: Matías; roles nominales en vacío explícito | Activo; T0 cerrada; ADR 0007 aceptado con banderas `false`; P0 implementado, E2E local/deploy y 8 migraciones; falta demo ensayada, evidencia live de canal (delegada), reset limpio y persistencia entre despliegues (B-135) |
| [`work/release-passport-llm/`](work/release-passport-llm/) | Pasaporte Laboral completo y agentes LLM (Smart Profile, Filter, Enrichment, evaluación) con Mistral configurable y fallo cerrado | Responsable de rol del carril Pasaporte y LLM; nominal en vacío explícito | Activo; integrado en `develop` (05ddfba); rama `fix/mistral-passport-live` prepara 61 casos live, arnés y Playwright; falta clave en Railway (B-138) y adaptar la web |
| [`work/agentes-dev/`](work/agentes-dev/) | Configurar orquestador y workers de proyecto en OpenCode, con guía y verificación | Coordinación documental provisional: Matías | Activo; configuración, guía y delegación real verificadas; integrado en `develop` el 2026-12-06; falta medir costo y calidad de delegación |
| [`work/croma-live-validation/`](work/croma-live-validation/) | Validar y corregir la integración real de Croma con el motor de confianza | Responsable de rol del carril Croma/Confianza; nominal en vacío explícito | Activo; contrato auditado, adaptador corregido, 26/26 consultas live OK, 26/26 citas verificadas, persistencia/trust card probadas y consulta real verificada en Railway |
| [`work/release-ui-qa/`](work/release-ui-qa/) | Integración funcional web, dashboard operacional, cliente offline aislado (B-134), auditoría de despliegue (B-135/B-136) y gate QA independiente | Responsable de rol Agente 4 (Frontend, UX/UI, Offline, Release/QA) | Integrado en `develop` (sobre `d700132`); 312 pytest + cruzados Croma/LLM, 13/13 Playwright Edge (B-134) y Docker build+persistencia B-135 aprobados; límites DEF-01..DEF-05 en HANDOFF |
| [`work/frontend-inicial/`](work/frontend-inicial/) | Web V4: design system, navegación por rol y pantallas conectadas al backend real, validadas con Playwright | Responsable de rol del carril Frontend/UX; nominal en vacío explícito | Activo; rama local `feat/frontend-inicial`; E2E 31/31 local; falta revisión, B-139 y decisión de integración |

En este cierre se archivaron `mvp-cuadrillas`, `release-passport-llm`, `croma-live-validation`,
`release-core-or`, `agentes-dev` y `release-ui-qa` porque su trabajo está en `develop`. Antes se archivaron
`acceso-demo`, `competitive-release-90`, `verificacion-core`, `worker-intelligence-passport` y
`release-trust-proof`. Su detalle histórico vive en [`archive/`](archive/) y su deuda operativa en `BACKLOG.md`.

Si dos personas necesitan el mismo slug, dividen el trabajo en slugs separados o coordinan para no
editar el mismo alcance. Un slug sin trabajo real se cierra y se archiva; no se mantiene “activo” por
inercia.

## Reglas

1. Nada nuevo en la raíz de `docs/` salvo `README.md`, `PROJECT_CONTEXT.md` y `ROADMAP.md`.
2. Cada slug abierto tiene `PLAN.md` y `HANDOFF.md`; pueden coexistir varios slugs activos.
3. Las especificaciones aprobadas viven en `plans/`.
4. La investigación reusable vive en `knowledge/`; no se duplica en `work/`.
5. Los documentos evergreen enlazan solo rutas estables; las rutas de slugs concretos viven en este
   mapa.
6. Slugs ASCII y sin datos personales.
7. `PLAN.md` ≤300 líneas y `HANDOFF.md` ≤175.

## Recorridos típicos

| Quiero… | Ruta |
|---|---|
| Entender qué es Yunta | `PROJECT_CONTEXT.md` |
| Ver las fases | `ROADMAP.md` |
| Revisar la decisión de producto | `decisions/0002-seleccion-coordinacion-cuadrillas.md` |
| Revisar el alcance por etapas | `decisions/0004-alcance-ampliado-por-etapas.md` |
| Revisar banderas y extensiones operacionales | `decisions/0007-extensiones-operacionales-por-bandera.md` |
| Revisar el login demo y sus límites | `decisions/0006-autenticacion-demo.md` |
| Revisar por qué la voz está activa en la demo | `decisions/0008-voz-habilitada-en-demo.md` |
| Ver el alcance y las pruebas del MVP | `plans/2026-12-05-mvp-cuadrillas.md` |
| Ejecutar el MVP, la demo y el pitch | `archive/mvp-cuadrillas/PLAN.md` |
| Revisar la validación live de Mistral y el Pasaporte | `archive/release-passport-llm/VALIDACION_MISTRAL_LIVE.md` |
| Ensayar la demo de 90 s y el pitch de 1:30 | `archive/mvp-cuadrillas/DEMO-90S.md` |
| Ensayar el pitch de 3 min (mesas) y de 4 min (escenario) | `archive/mvp-cuadrillas/PITCH-3MIN.md` |
| Revisar el track y la rúbrica | `knowledge/track-4.md` |
| Evaluar coordinación de cuadrillas | `knowledge/coordinacion-cuadrillas.md` |
| Revisar fundamentación matemática OR y análisis de solvers (insumo T1/T10) | `knowledge/fundamentacion-matematica-motor-optimizacion.md` |
| Revisar las hipótesis comerciales | `knowledge/estrategia-comercial.md` |
| Revisar confianza, verificación y mentoría | `knowledge/mentoria-joaquin-lavin-2026-12-05.md` |
| Comparar las ideas | `knowledge/candidatos.md` |
| Revisar evidencia de Chile | `knowledge/investigacion-chile.md` |
| Ver competidores y sustitutos | `knowledge/competencia.md` |
| Entender offline e internacionalización | `knowledge/offline-internacional.md` |
| Diseñar una capa de ejecución | `knowledge/ejecucion-rural.md` |
| Usar NFC en una demo | `knowledge/nfc-campo.md` |
| Procesar documentos con revisión humana | `knowledge/procesamiento-documental.md` |
| Diseñar un agente con alcance y costo explícitos | `knowledge/agentes-confiables.md` |
| Comparar orquestadores de agentes y delegación | `knowledge/orquestacion-agentes.md` |
| Revisar el orquestador de agentes elegido | `decisions/0009-orquestacion-agentes-opencode.md` |
| Usar el orquestador con subagentes en OpenCode | `guides/orquestacion-agentes.md` |
| Preparar entrevistas | `guides/validacion-usuarios.md` |
| Preparar una demo honesta | `guides/demo.md` |
| Conectar una función o el frontend al Core | `guides/integracion-backend.md` |
| Integrar transporte, QR/OTP y dashboard del candidato | [BACKEND_FINAL_RELEASE.md](BACKEND_FINAL_RELEASE.md) |
| Probar WhatsApp real entre dos teléfonos | `guides/canal-whatsapp-live.md` |
| Validar el contrato HTTP y ver todas las rutas | `guides/verificacion-api.md` |
| Comparar herramientas gratuitas de documentación y validación de API | `knowledge/validacion-contratos-api.md` |
| Publicar un repo o artefacto | `guides/publicacion-segura.md` |
| Probar errores, permisos y canales de un agente | `guides/pruebas-agentes.md` |
| Retomar un trabajo activo | `work/` |
| Ver lo publicado | `../CHANGELOG.md` |
