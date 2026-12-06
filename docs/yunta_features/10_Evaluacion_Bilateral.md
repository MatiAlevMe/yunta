# F10 — Evaluación bilateral por hechos y reconvocatoria positiva

**Prioridad B · confianza e impacto.** Dependencias 04, 06, 13; consumidores 02, 09, 11, 05 opcional. Fuera del P0 aprobado; requiere ADR, revisión legal/privacidad y mecanismo de rectificación. No ranking público de trabajadores, listas negras, estrellas, inferencia de confiabilidad ni exclusión por evaluación.

## Historias

Después de una jornada cerrada, trabajador responde voluntariamente (por texto/voz/UI): ¿se respetó remuneración acordada?, ¿horario y transporte prometidos?, ¿condiciones básicas declaradas (agua, baño, sombra cuando aplique)? Separar ítems, `SI|NO|NO_APLICA|NO_SE|PREFIERO_NO_RESPONDER`; no obligar a opinar ni afirmar que respuesta prueba pago. Contratista registra hecho operacional de asistencia vía F13 (no duplicarlo) y puede indicar «volvería a convocar» como señal positiva contextual. La falta de respuesta o ausencia nunca resta puntaje, bloquea acceso o genera blacklist. Permitir explicación/revisión sin exponer información personal a terceros.

## Entidad y API

`Evaluation`: id, tenant_id, assignment_id, direction `WORKER_TO_CONTRACTOR|CONTRACTOR_TO_WORKER`, reporter_id (restringido), subject_ref, answers versionadas, source_event_id, status `SUBMITTED|UNDER_REVIEW|CORRECTED|WITHDRAWN`, submitted_at, version, provenance. Única por dirección/asignación; historial de correcciones, no sobrescribir. `POST /api/evaluations` `{assignment_id,direction,answers,expected_proof_version?}`; actor y dirección derivados de auth; solo tras jornada cerrada o excepción revisada, no evaluaciones de no participantes; `PATCH /api/evaluations/{id}` para rectificación propia, `POST /api/evaluations/{id}/appeal` revisión autorizada. `GET /api/contractors/{id}/compliance?from=&to=` agregado permitido. No entregar respuestas individuales al contratista si prometemos anonimato; pseudonimización interna no es anonimato garantizado en muestra pequeña. No enviar audio crudo a contraparte.

## Cálculo honesto del índice

Por pregunta q y ventana definida (p. ej. 90 días, propuesta configurable), `n_q=count(SI o NO de registros vigentes)` y `rate_q=count(SI)/n_q`. No imputar desconocidos/NA/silencio, no combinar pago con horario en frase si son ítems distintos. Mostrar denominador y fecha; suprimir porcentajes cuando `n_q<k` (propuesta k=5 y al menos 5 personas distintas, revisión de reidentificación; demo 8–10 trabajadores puede no alcanzar umbral, mostrar «muestra insuficiente»). Si se desea un índice global, definirlo como media de tasas elegibles con igual peso por ítem y reportar cobertura/denominadores; no equiparar al cumplimiento legal. Preferir tarjetas por ítem. No mezclar datos sintéticos con reales. Los reports son declaraciones, no auditoría independiente. Si existe disputa, excluir temporalmente del agregado hasta resolución con registro de motivo, sin ocultar sistemáticamente críticas. No crear un puntaje individual del trabajador. Señal `reinvite_positive` solo visible al propio contratista/trabajador y con posibilidad de corrección. Si ADR autoriza usarla, desempate limitado posterior a cobertura y preferencias (F05), con alternativa sin historial y auditoría de equidad; desactivada por defecto.

## UI, agente y privacidad

Solicitar al cierre, una pregunta por mensaje, permitir omitir/retirar. Mostrar al trabajador condiciones de oferta y agregados por ítem: «8 de 10 respuestas indican que se respetó el horario (últimos 90 días)», nunca «empresa 80% legal». Mostrar falta de evidencia sin penalización. Contratista ve asistencia operacional, opciones de reconvocatoria explícita, agregados autorizados; no listado de personas que criticaron. Registrar auditoría de acceso; retención definida antes de datos reales.

## Tareas/pruebas

E01 solo actor participante y jornada cerrada; E02 duplicado no suma; E03 corrección recalcula; E04 NA/silencio no denominator; E05 k bajo suprime; E06 casos disputados fuera de agregado y visible revisión; E07 no evaluación ajena/cross tenant; E08 retiro no genera penalización; E09 cambiar idioma/atributo protegido no altera propuesta; E10 F13 asistencia no duplicada; E11 reconvocatoria positiva opcional no reduce cobertura ni excluye novatos; E12 evaluación sintética nunca se muestra como historial real.

**DoD:** evaluación real del fixture por dos roles, agregado reproducible con denominadores, pruebas privacidad y trazabilidad. Si muestra insuficiente, demostrar la lógica sin inventar porcentajes. No presentar ranking, certificación o pago comprobado.
