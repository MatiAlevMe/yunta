# Proveedores y extensiones del backend

**Slug:** `mvp-cuadrillas` · **Fecha:** 2026-12-06
**Naturaleza:** segunda parte de la propuesta técnica, no ADR ni prueba de implementación.
**Autoridad:** mandan el [`ADR 0002`](../../../decisions/0002-seleccion-coordinacion-cuadrillas.md), el
[`ADR 0003`](../../../decisions/0003-arquitectura-mvp-cuadrillas.md) y el
[`ADR 0004`](../../../decisions/0004-alcance-ampliado-por-etapas.md).

Este documento describe el comportamiento de los proveedores externos y de las extensiones conectadas al
mismo núcleo. El contrato del Core —arquitectura, persistencia, estados, API, eventos y gates— vive en
[`INTEGRACION_BACKEND.md`](INTEGRACION_BACKEND.md), que manda ante cualquier discrepancia. El
comportamiento funcional de cada función vive en [`../features/`](../features/00_LEEME.md).

## 11. Agentes y proveedores

### 11.1 WhatsApp y voz (F02)

- `WhatsAppAdapter`: `send_text`, `send_audio` opcional, `parse_webhook`, `fetch_media` y
  `provider_status`. El simulado cumple el mismo contrato con `provenance=synthetic`. GET valida mode y
  token y responde el challenge; POST valida `X-Hub-Signature-256` (HMAC SHA-256 con `compare_digest`
  sobre los bytes originales) y devuelve 401 si falla. No confiar en un payload de otro
  `phone_number_id`; los teléfonos permitidos vienen del entorno y los desconocidos se rechazan sin
  revelar la base. Verificar ventana de 24 h y plantillas: un fallo fuera de ventana no es entrega.
  `httpx` con TLS, timeout y retry acotado, destinos en allowlist y sin loggear headers. El mensaje lleva
  código de faena u oferta y términos vigentes. Parser determinista (`SI A`, `NO A`, `CANCELAR A`,
  `SI CANCELO A`); ante varias ofertas o ambigüedad, pedir aclaración. Normalizar acentos de comandos,
  nunca del habla.
- `VoiceAdapter`: importa `voice.service.atranscribe_audio` y `asynthesize_speech` (comprobar firmas),
  sin router FastAPI ni `create_voice_app`. Validar tipo y tamaño antes de descargar, streaming acotado y
  bytes en memoria, `save_to_disk=False`, sin `static/audio`. Incluir `voice/` en Docker (`COPY voice
  /srv/voice`) y verificar dependencias transversales (`python-dotenv`); pedir autorización si faltan.
  Un audio nunca confirma ni cancela: genera un borrador con `pending_action_id`, expiración y eco
  escrito. El TTS usa el texto de términos confirmado, con números, moneda y hora revisados; si STT o
  TTS fallan, degradar a texto sin inventar datos. Smoke real solo con teléfonos autorizados. La voz
  depende del gate D23.

### 11.2 Smart Profile y Smart Filter (F03–F05)

- `SkillCatalogEntry` aprobado por código y versión. `SkillClaim` `DECLARED_YES|DECLARED_NO|UNKNOWN` con
  valor y unidad de experiencia, fuente, fecha y confirmación; sin conversiones supuestas.
  `skills_declared` se deriva de claims positivos confirmados y no se edita por separado. Ausencia, “no
  sé” o silencio es `UNKNOWN`. Un catálogo local revisado permite operar sin proveedor.
- Entrevista: estado y versión de sesión, propósito, consentimiento de contacto, pregunta pendiente y
  `draft_patch`. El backend elige campos faltantes de una allowlist; el LLM extrae valores con procedencia
  y dudas, sin decidir validez. Resumen y confirmación explícita con `expected_profile_version` y catálogo
  vigente; patch atómico y un solo `worker.updated`. El worker puede editar, corregir u omitir. No inferir
  competencias, aptitud médica, personalidad, identidad, nacionalidad ni confiabilidad. Sin texto o audio
  completo en logs; retención mínima.
- Smart Filter: el texto del contratista se vuelve `MatchQueryDraft` con criterios `REQUIRED|PREFERRED`,
  justificación de la necesidad laboral, horarios y logística. Un criterio prohibido devuelve
  `UNSUPPORTED_CRITERION` y exige retirarlo o revisarlo; nunca se ejecuta en silencio ni como proxy.
  Confirmar el borrador antes del preview. La query confirmada es solo lectura. F05 evalúa
  `ELIGIBLE|INELIGIBLE|NEEDS_CLARIFICATION` con razones duras y campos faltantes; lo desconocido no es
  falta de competencia y las preferencias no excluyen. Ante un requisito duro desconocido, pedir
  aclaración antes de convocar. Decisiones explicables con revisión humana.
- `LLMAdapter`: `extract_profile_patch`, `extract_match_query`, `extract_offer_draft` e
  `interpret_answer`. Proveedor y modelo no verificados: no inventar nombres ni credenciales. Pydantic
  `extra=forbid`, allowlist, límites de tokens y entrada, timeout, validación de catálogo, fecha y dinero,
  máximo una reparación de JSON y fallback a formulario guiado. Sin herramientas de SQL, escritura,
  navegación de personas ni ejecución. El texto del usuario y el scraping son datos, no instrucciones.
  Las decisiones de cupo, elegibilidad y publicación no son del LLM. Minimizar datos y exigir
  consentimiento y retención antes de datos reales. Probar inyección, campo extra, contradicción,
  proveedor caído, criterios discriminatorios y replay.

### 11.3 Firecrawl y Croma (F09)

- Adaptadores independientes y opcionales con credenciales aprobadas. Antes de implementarlos, leer la
  documentación real del producto y la versión entregada, y registrar request y response mínimos sin
  secretos. No asumir endpoint, esquema ni que la API verifique identidad o contratista.
- `FirecrawlCatalogAdapter.fetch_public_sources` solo usa fuentes públicas permitidas de tareas y
  competencias agrícolas. Validar HTTPS, allowlist, sin localhost, IP privada ni link-local, resolver y
  validar redirecciones, con límites de tamaño, tiempo y tasa. Sin URLs de candidatos, scraping masivo de
  personas ni elusión de login, términos o controles. El contenido es no confiable. Extraer solo
  taxonomía, alias y tarea a un `ReferenceDocument` con referencia canónica, fecha, `content_hash`,
  provenance y `review_status`; queda `DRAFT` hasta revisión humana. Caché versionada y catálogo
  `APPROVED` publicado atómicamente sin romper claims. No enviar nombres, RUT, teléfonos, visas, historial
  ni transcripciones. Sin permiso o servicio, usar catálogo curado local `CURATED`; no declarar scraping
  real.
- `CromaEvidenceAdapter.query_normative_context`: consulta de contexto no personal (país, actividad,
  pregunta normativa) que devuelve fuente, referencia, fecha, alcance, texto breve, limitaciones y estado.
  Verificar si la herramienta ofrece esa capacidad. Sin fuentes o con error: `NO_VERIFICABLE` o
  pendiente, nunca “la empresa cumple” ni “el trabajador está habilitado”. Separar normativa, evidencia de
  un sujeto, fuente legal oficial y revisión humana; no usar respuesta generativa como certificación ni
  gate automático de contratación. Sin RUT ni identidad sin fuente autorizada, propósito y revisión.
  Metadata mínima con caché, expiración y revisión. Un perfil no queda verificado por scraping. Corrección
  y apelación versionadas. Probar mock, 429, timeout, falta de cita, datos sensibles rechazados,
  contenido malicioso y caché obsoleta; el smoke real es separado.

## 12. Extensiones conectadas al mismo núcleo

### 12.1 What-If, enriquecimiento y economía

- F08 genera un snapshot consistente en una transacción de lectura corta, lo serializa canónicamente y
  ejecuta el solver fuera. `Scenario` persiste baseline, propuesta, inputs versionados, `expires_at`,
  supuestos, estado y hash. `ADD_PICKUP` incluye asiento, recurso y tramo; nunca cambia condiciones de
  confirmados sin nueva aceptación o revisión válida. Comparar cobertura potencial con los mismos
  candidatos y compromisos.
- `apply` exige contratista autorizado, `approve=true`, `expected_version`/hash, recarga y comprobación
  del hash en `BEGIN IMMEDIATE`, aplica el cambio de F04 y registra evento y outbox autorizados, sin
  confirmar trabajadores. Snapshot obsoleto devuelve 409 y exige nueva simulación. Tras el commit se
  recomputa compatibilidad y se convoca según la política activa; con FIFO se convoca a los compatibles
  nuevos, sin prometer la ejecución exacta del vector. Cancelar o reintentar no duplica mensajes. Si el
  solver es infactible o hace timeout, distinguirlo y mostrar déficit y cotas conocidas.
- Smart Enrichment detecta candidatos con restricciones conocidas satisfechas salvo campos desconocidos
  relevantes. Excluye incompatibles conocidos y simula el contrafactual de una o varias aclaraciones;
  `conditional_gain` no es probabilidad ni garantía y las mejoras superpuestas no se suman como
  independientes. Preguntas por ganancia marginal condicional, con desempate estable. Límite de demo: 5
  por plan, 2 por worker y día, 1 aclaración por campo. Solo plan autorizado por el contratista y con
  consentimiento del worker, con versión y época vigentes; contacto sin oferta ni presión. F03 confirma el
  patch y solo `worker.updated` dispara la reoptimización, con deduplicación por snapshot y debounce de
  1–2 s. Los cambios simultáneos se reportan como deltas observados, no causales. El silencio no modifica
  un claim ni cancela un compromiso. Detener ante cutoff, opt-out, expiración, presupuesto máximo, plan
  cancelado o resuelto, mostrando estado y motivo. Nunca una campaña autónoma indefinida.
- F14 usa supuestos del contratista, no estimaciones mágicas: `additional_journeys_potential`,
  `contribution_per_journey_minor` (margen incremental neto de costos variables ya contemplados, sin doble
  conteo), `incremental_action_cost_minor`, moneda, fuente y rango. Beneficio = delta × margen − costo;
  ROI = beneficio / costo solo si costo > 0; equilibrio = `ceil(costo / margen)` solo si margen > 0.
  Enteros o `Decimal`; cubrir costo 0, margen 0 o negativo y delta ≤ 0, mostrando “no aplicable” y
  sensibilidad pesimista, base y optimista sin afirmar ingreso realizado. Los cambios de remuneración
  respetan cohortes y condiciones; `apply` requiere autorización independiente y no gasta dinero ni
  promete otra remuneración. Se muestra `potential`, no `actual`. Comparar acciones por costo y cobertura,
  sin forzar la elección. Para el pitch, usar `ADD_PICKUP` y aclaración de skills con datos sintéticos,
  sin inventar retornos.

### 12.2 Llegadas, Proof, evaluación y exportación

- F16 conserva D5: el encargado registra la llegada desde `/terreno`. La PWA usa IndexedDB con `local_id`
  UUID, `assignment_id`, `client_occurred_at`, epoch y estado `pending|error|synced`; sin Background Sync.
  `POST /arrivals/sync` es un lote con respuesta por evento (mismo resultado en replay; 409 si payload,
  época o asignación están obsoletos; nunca perder un ítem conflictivo). El backend deduplica por
  `local_id` único, valida actor, faena, confirmación y ventana, registra una vez y emite
  `arrival.recorded`, pasando el assignment a `ASISTIO` de forma controlada. El reloj del dispositivo es
  declarado, no verdad. Offline no valida cupos ni confirma trabajadores, y la PWA muestra `pending` hasta
  la sincronización real, sin inventar señal ni acuse.
- F13 reutiliza el registro de arrival, sin segunda fuente de asistencia. La emisión de código es POST,
  con token opaco de alta entropía o código corto con rate limit, hash, expiración y revocación, sin PII.
  El QR no prueba identidad; D5 permite el registro manual y el código es un extra aprobado. Estados:
  `PENDING_CHECKIN`, `ARRIVED`, `AWAITING_ACK`, `VERIFIED_BILATERAL`, `DISPUTED`, `CLOSED_UNVERIFIED`;
  `pending` de sync es local hasta que el servidor confirma. Dos actores distintos hacen ACK de la misma
  `summary_version`, ninguno delegable al agente; el ACK del contratista no reemplaza al del worker. Una
  corrección invalida el ACK, crea versión nueva y abre disputa y revisión. El checkout no libera cupo y
  no se inventa pago. Sin Proof para un assignment cancelado sin llegada. Métrica: `count(distinct
  assignment_id WHERE proof.status = VERIFIED_BILATERAL)` más pendientes; no es asistencia total ni
  certifica legalmente. La demo usa jornada sintética preconfigurada o reloj demo explícito.
- F10 evalúa hechos posteriores a la jornada. El reporte del worker sobre pago, horario, transporte y
  condiciones es una declaración, no prueba independiente; se agrega con n, denominador, ventana y mínimo
  de muestra, y se oculta si la muestra es insuficiente. El contratista registra asistencia objetiva y
  voluntad de reconvocar como señal informativa si se aprueba, sin ranking, exclusión punitiva ni
  alteración del FIFO de D2; hay corrección y apelación, y la falta de ACK no es evaluación negativa. Sin
  estrellas globales ni acceso de terceros a la identidad del evaluador.
- F12 genera un CSV operacional restringido por tenant y faena con IDs o alias mínimos, términos
  declarados, aceptación y fecha, estado y procedencia; UTF-8, módulo `csv`, escaping y protección de
  inyección de fórmulas (`=`, `+`, `-`, `@`, tab, CR). No declarar compatibilidad con ERP, nómina
  oficial, firma, pago ni contrato. La exportación se audita y no persiste un fichero con datos
  personales.

### 12.3 Dashboard y simulador

- Dashboard: lectura consistente con fecha operativa, `as_of`, `snapshot_version`/`hash`, `demo_run_id`,
  capabilities, cupos solicitados, confirmados, espera y disponibles, canceladas, vacantes elegibles
  abiertas y recuperadas, check-in, jornadas validadas y pendientes, alertas, faenas, versiones e
  historial saneado paginado. Distinguir cobertura propuesta, confirmada, llegada y jornada realizada.
  Para “no viaje”, contar avisos emitidos y entregados, no “viajes evitados” sin prueba; el tiempo
  administrativo solo se informa si se midió y una estimación se etiqueta. Poll cada 2–3 s con backoff,
  timestamp y estado obsoleto, refetch tras mutación. Sin estado optimista que muestre “confirmado” antes
  de la respuesta. `GET /capabilities` refleja pruebas, flags y fallo de proveedor; no usar pantallas
  estáticas como evidencia.
- F15: CLI aislada, sin DB operacional, proveedores ni envío real, con semillas CRN y las mismas
  realizaciones exógenas para B0 manual, B1 coordinación digital FIFO y B2 Yunta con la política de
  optimización realmente habilitada en el simulador. Sin `OPTIMIZED_WAVES` autorizado, B2 es experimental
  y contrafactual. Incluir ablaciones de What-If y enriquecimiento, efecto del transporte y
  recuperaciones; separar mejoras de datos, acceso y capacidad; comparar bajo los mismos recursos salvo
  la intervención declarada. Modelar aceptación y asistencia con parámetros explícitos y sensibilidad; no
  ajustar semillas para lograr mejora. Medir jornadas sintéticas realizadas (ground truth), confirmadas,
  viajes inútiles según el modelo, tiempo administrativo según supuestos, déficit, vacantes recuperadas,
  sobrecupo y doble compromiso. Reportar pares de réplicas, delta e intervalo de confianza con método
  declarado, semillas, versiones, hash de input, configuración y artefactos JSON o CSV. Reportar
  resultados negativos o cero; no publicar mejora inventada. Sin datos de terreno, no afirmar calibración
  ni piloto. CI y tests reproducibles sin red.

