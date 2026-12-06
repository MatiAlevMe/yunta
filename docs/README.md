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

Pueden coexistir varios slugs, uno por flujo de trabajo independiente. No hay un “slug activo único”:
cada uno tiene responsable de rol, alcance y `HANDOFF.md` propios. Este índice debe listarlos todos y
retirar los que se archiven.

| Slug | Objetivo | Responsable | Estado |
|---|---|---|---|
| [`work/motor-confianza/`](work/motor-confianza/) | Evidencia, Proof, evaluacion bidireccional y perfil laboral para F09/F13/F10/F03 | Responsable del motor de confianza | BUILD verificado sin red; integracion backend y prueba Croma pendientes |
| [`work/mvp-cuadrillas/`](work/mvp-cuadrillas/) | Implementar MVP, prototipo, demo, pitch y despliegue de coordinación de cupos | Por definir en reunión; Matías — coordinación documental provisional | Activo; P0 congelado; ADR 0003 aceptado; backend mínimo en Railway; propuesta funcional y de backend en el slug; T0 pendiente; núcleo en `backend-core` (archivado READY) y frontend mock en `app/web` (slug `frontend-mvp` archivado) |
| [`work/optimization-engine/`](work/optimization-engine/) | Calcular propuestas multifaena, diagnóstico y What-If sintético | Responsable del motor matemático YOE/F05 | Activo; BUILD verificado y publicado en `develop`; integración y simulación F15 pendientes; estado en el `HANDOFF.md` |
| [`work/what-if-descriptivo-economico/`](work/what-if-descriptivo-economico/) | Diagnóstico contrafactual F08 y estimación económica F14 sobre el motor F05 | Responsable de What-If prescriptivo y económico | BUILD verificado; puertos listos para integración futura, sin conexión al Core |
| [`work/smart-recovery-engine/`](work/smart-recovery-engine/) | Evaluar recuperación FIFO, continuidad voluntaria y costo de oportunidad de F07 | Responsable de Smart Recovery F07 | Activo. Motor y reintentos verificados. Pendientes la conexión con H2 y F15. |
| [`work/channels-voice/`](work/channels-voice/) | Integrar ElevenLabs como biblioteca interna (D23, `scribe_v2` auto-detect + `eleven_v3` `es`/`ht`), traducción bidireccional y webhook firmado WhatsApp (T2/T5) | Voz y canales | Activo; integrado en `develop`; listo para configuración de variables en Railway dev y pruebas live |
| [`work/whatsapp-core-e2e/`](work/whatsapp-core-e2e/) | Conectar webhook WhatsApp + Voz (D23, `es`/`ht`) y despacho `outbox` con `AssignmentService` y `RecoveryService` del Backend Core READY | Voz y canales | Activo; integrado en `develop`; 151 pruebas en verde; listo para `WHATSAPP_WORKER_MAP` en Railway dev y prueba live T2 |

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
| Ver el alcance y las pruebas del MVP | `plans/2026-12-05-mvp-cuadrillas.md` |
| Ejecutar el MVP, la demo y el pitch | `work/mvp-cuadrillas/PLAN.md` |
| Revisar el track y la rúbrica | `knowledge/track-4.md` |
| Evaluar coordinación de cuadrillas | `knowledge/coordinacion-cuadrillas.md` |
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
| Publicar un repo o artefacto | `guides/publicacion-segura.md` |
| Probar errores, permisos y canales de un agente | `guides/pruebas-agentes.md` |
| Retomar un trabajo activo | `work/` |
| Ver lo publicado | `../CHANGELOG.md` |
