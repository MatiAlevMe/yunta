# F09 — Confianza bilateral, prevalidación documental y evidencia Croma

**Prioridad B diferenciadora · impacto/confianza y creatividad.** Depende 03, 04; integra F02/10/12. Propuesta expresamente fuera del P0. Antes de datos reales: ADR de confianza, revisión legal/privacidad, fuente autorizada, corrección y apelación. No se verificó API de Croma ni cobertura de registros; no inventar endpoints, tokens, fuentes ni certificación. Sin OCR ni fotos reales en demo.

## Resultado funcional

Trabajador conoce quién ofrece la faena y qué condiciones declara, puede consultar evidencia normativa contextual. Contratista revisa estados documentales/habilitantes pertinentes y fechas sin exponer documentos crudos. El sistema registra fuente, fecha, alcance, estado y limitaciones. Separa identidad, habilitación, condiciones, historial de hechos; ninguna consulta sola significa «trabajador serio», ni «contratista sin infracciones». Sello de cuadrilla, si aprobado, muestra señales desagregadas: compromiso único, documentación revisada en alcance específico y hechos positivos disponibles, nunca certificación oficial. Datos demo sintéticos marcados de forma visible, sin sello que simule verificación real.

## Contrato y modelo

`EvidenceRecord` de 01 más `subject_type=WORKER|CONTRACTOR|FAENA`, `evidence_kind=DECLARATION|DOCUMENT_REVIEW|NORMATIVE_REFERENCE|AUTHORIZED_REGISTRY`, `status=PENDIENTE|EVIDENCIA_REVISADA|REQUIERE_ACLARACION|NO_VERIFICABLE`, `source_title`, `source_reference`, `retrieved_at`, `scope`, `summary`, `reviewer_ref?`, `expires_at?`, `provenance=SYNTHETIC|LIVE|CACHED|DECLARED`, `limitations`, `version`. Evidencia normativa no es verificación de identidad. Guardar metadata mínima y referencia, no fotos, RUT, visas, antecedentes penales ni documentos crudos en repo; acceso restringido por propósito. `POST /api/evidence/review` rol autorizado, crea solicitud/registro; `GET /api/evidence/{subject_id}` devuelve solo alcance permitido; `POST /api/evidence/{id}/correct` y `/appeal` registra corrección y revisión; no borrar histórico en silencio. Worker solo sus datos y evidencia pública autorizada del contratista, contratista solo documentación necesaria de su base.

## Adaptador Croma (contrato candidato, no API afirmada)

`EvidenceProvider.query(query:EvidenceQuery)->EvidenceResponse` con `query.kind`, texto contextual no personal, jurisdicción, fecha de consulta; respuesta `status`, `references[] {title,url_or_id,retrieved_at,excerpt_or_summary}`, `limitations`, `provider_request_id?`, `provenance`. Primero confirmar documentación real de API, términos, costo, límites, autenticación, cobertura, fuente original y permiso de transmitir datos; si no hay acceso, adaptador fake SOLO test y UI «no disponible/no verificable». No enviar RUT ni datos identificatorios en consulta normativa de demo. LLM puede resumir citas reales, no crear links ni afirmar legalidad; si falta fuente, status NO_VERIFICABLE. Timeout, 429, 5xx, cero resultados y cache vencida no implican incumplimiento ni ausencia de infracciones. Cache por query normalizada/jurisdicción/versión, TTL configurable según fuente; mostrar fecha y cache. Croma no bloquea publicación del flujo sintético si falla, pero condiciones obligatorias F04 siguen válidas.

## Flujo y UI

1. Al confirmar borrador F04, consulta contextual «requisitos de información de jornada y transporte en trabajo agrícola Chile» si proveedor autorizado. Presentar cita original, fecha y alcance, no asesoría definitiva. Usuario revisa antes de publicar; no modificar montos automáticamente.
2. Perfil F03 muestra `pendiente` o `evidencia revisada` por tipo específico; registrar revisión humana y vigencia cuando corresponda. Alertas documentales propuestas 30/14/7 días a persona/rol autorizado, dedupe por evidencia/fecha/umbral, no cancelar cupo automáticamente al vencer; revisión humana. Fecha desconocida no inventar.
3. Oferta trabajador muestra contratista declarado, condiciones, fuente de normativa y F10 índice agregado si disponible, con tamaño de muestra. Ver estado y pedir corrección. Pre-arribo regional/internacional solo visión futura: mismo perfil sin nacionalidad en ranking, habilitación/visas requieren proceso autorizado, no prometer permiso migratorio.
4. No generar badge global «verificado» con un registro positivo. Si el equipo aprueba una tarjeta de confianza, usar «Compromiso horario sin conflicto», «Evidencia documental revisada: [tipo]», «Asistencia registrada: [n]» con fecha y límites; ocultar señales no disponibles. F05 no usa estado legal ni reputación como filtro automático sin revisión y criterio legal.

## Tareas y aceptación

- Memo de proveedor y revisión de riesgos antes de conexión; adapter + mocks contractuales; schemas y almacenamiento mínimo con RBAC, auditoría, corrección/appeal; UI de estados y fuente.
- T01 fuente real con cita válida y fecha (smoke manual, si acceso); T02 429/sin token → NO_VERIFICABLE y texto claro; T03 cero resultados no «cumple»; T04 cita ausente o inventada rechazada; T05 cache expirada etiquetada; T06 otro tenant no accede; T07 no PII en payload/log; T08 corrección/appeal versionada; T09 expiración 30/14/7 notifica una vez, no cancela; T10 fixture identificado como sintético; T11 lenguaje/nacionalidad no afectan ranking; T12 caída Croma no bloquea núcleo de cupos.

**DoD:** si proveedor probado, una consulta real citada en oferta; si no, evidencia de limitación y feature flag off para demo. No vender Croma como certificador ni prometer verificación oficial. Mantener mecanismos humanos y legales para cualquier dato real.
