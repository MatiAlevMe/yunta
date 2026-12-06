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

El Pasaporte Laboral estÃ¡ integrado en `develop` y accesible desde ambas sesiones: WORKER mediante
`WorkerPassportView` y CONTRACTOR mediante la consulta autorizada del Pasaporte. Proof aplica tenant,
rol y participaciÃ³n; las evaluaciones requieren cierre Proof; la disponibilidad semanal se renueva al
construir snapshots; los enlaces compartidos respetan tenant, expiraciÃ³n y revocaciÃ³n. VerificaciÃ³n:
148 pruebas backend, 65 pruebas de optimizaciÃ³n, typecheck y build web aprobados. Mistral/WhatsApp live,
Playwright independiente y Docker quedan condicionados a credenciales/herramientas externas.

Pueden coexistir varios slugs, uno por flujo de trabajo independiente. No hay un “slug activo único”:
cada uno tiene responsable de rol, alcance y `HANDOFF.md` propios. Este índice debe listarlos todos y
retirar los que se archiven.

| Slug | Objetivo | Responsable | Estado |
|---|---|---|---|
| [`work/mvp-cuadrillas/`](work/mvp-cuadrillas/) | Implementar MVP, prototipo, demo, pitch y despliegue de coordinación de cupos | Por definir en reunión; Matías — coordinación documental provisional | Activo; P0 congelado; ADR 0003 aceptado; Core, WhatsApp y voz integrados (T2 y B-124 en vivo pendientes); T0 pendiente; UI HTTP pública; E2E local de 15 pasos; despliegue con 7 migraciones y canal simulado verificado el 2026-12-06; auditoría cruzada en `verificacion-core` |
| [`work/acceso-demo/`](work/acceso-demo/) | Login demo con usuarios, contraseñas, roles y sesiones persistidas en SQLite | Por definir; Matías — coordinación documental provisional | Activo; ADR 0006; backend, web y Playwright local/deploy verificados; rate limiting en memoria (B-127) y seis usuarios demo (W01–W04); E2E local de 15 pasos OK; falta cargar `DEMO_PASSWORD_TRABAJADOR3/4`, redesplegar y reiniciar la base para una demo limpia |
| [`work/competitive-release-90/`](work/competitive-release-90/) | Integración end-to-end de motores OR/What-If/Confianza, agentes, benchmark F15 CRN y PWA offline real | Equipo integral Yunta (integrado en `develop`) | Integrado en `develop`; `ADR 0007` propuesto; banderas apagadas por defecto; pendiente validar rollout en Railway y eventual PR a `main` |
| [`work/worker-intelligence-passport/`](work/worker-intelligence-passport/) | Pasaporte Laboral, agentes LLM estructurados, confianza bilateral e integración de evidencia | Equipo Yunta | Integrado en `develop`; UI WORKER/CONTRACTOR, permisos Proof, disponibilidad y shares verificados; live Mistral/WhatsApp, Playwright independiente y Docker requieren entorno/credenciales |
| [`work/verificacion-core/`](work/verificacion-core/) | Contrastar el código del núcleo con su documentación, corregir discrepancias y dejar la suite reproducible | Por definir; Matías — coordinación documental provisional | Activo; rama `fix/verificacion-core`; auditoría de 4 frentes en `AUDITORIA.md`; defectos de seguridad y recuperación corregidos con prueba; suite completa reproducible desde un entorno limpio |
| [`work/worker-intelligence-passport/`](work/worker-intelligence-passport/) | Pasaporte Laboral, agentes LLM estructurados, confianza bilateral e integración de evidencia | Equipo Yunta | Integrado en `develop`; UI WORKER/CONTRACTOR, permisos Proof, disponibilidad y shares verificados; live Mistral/WhatsApp, Playwright independiente y Docker requieren entorno/credenciales |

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
| Revisar el login demo y sus límites | `decisions/0006-autenticacion-demo.md` |
| Revisar por qué la voz está activa en la demo | `decisions/0008-voz-habilitada-en-demo.md` |
| Ver el alcance y las pruebas del MVP | `plans/2026-12-05-mvp-cuadrillas.md` |
| Ejecutar el MVP, la demo y el pitch | `work/mvp-cuadrillas/PLAN.md` |
| Ensayar la demo de 90 s y el pitch de 1:30 | `work/mvp-cuadrillas/DEMO-90S.md` |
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
| Preparar entrevistas | `guides/validacion-usuarios.md` |
| Preparar una demo honesta | `guides/demo.md` |
| Conectar una función o el frontend al Core | `guides/integracion-backend.md` |
| Probar WhatsApp real entre dos teléfonos | `guides/canal-whatsapp-live.md` |
| Validar el contrato HTTP y ver todas las rutas | `guides/verificacion-api.md` |
| Comparar herramientas gratuitas de documentación y validación de API | `knowledge/validacion-contratos-api.md` |
| Publicar un repo o artefacto | `guides/publicacion-segura.md` |
| Probar errores, permisos y canales de un agente | `guides/pruebas-agentes.md` |
| Retomar un trabajo activo | `work/` |
| Ver lo publicado | `../CHANGELOG.md` |
