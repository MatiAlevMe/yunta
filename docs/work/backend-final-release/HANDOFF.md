# Handoff del cierre técnico del backend

El cierre está integrado en `develop` (merge `3de3002`) e incluye las migraciones 012 y 013. La
validación de la revisión desplegada, el prompt `smart_profile.v4` y la persistencia entre
redespliegues siguen pendientes. La guía de API cubre DTO, permisos y procedimientos.
[Contrato para frontend](../../BACKEND_FINAL_RELEASE.md)

## Matriz de entrega

| Subsistema | Implementación | Integración | Pruebas | Validación live | Pendientes |
|---|---|---|---|---|---|
| Backend transaccional | DEF-04 y DEF-03 implementados en `services/{faenas,transport,dashboard,assignments}.py` y rutas/DTO | Transporte enlazado con ofertas, términos, historial, F05, F07 y dashboard | Validado localmente con faena y ruta creadas por HTTP, última plaza concurrente, recuperación y CSV. `test_backend_final_release.py` y `test_release_qa_gate.py` | Salud y readiness accesibles; validación de la revisión desplegada pendiente | Integrado en `develop`; verificar la revisión desplegada |
| Motores matemáticos | F05 usa una solución inicial factible en `optimization/yunta_opt/solver.py`. F07 comparte elegibilidad de lectura y escritura | Propuesta F05, despacho gobernado, FIFO, recuperación y What-If consumen el snapshot | Validado localmente en suite y benchmark. 36 muestras por revisión con 0 violaciones. Mediana en estrés 7→644, FIFO 624 | F05/F07 y diagnóstico What-If verificados en Railway por HTTP 200 en modo de lectura | Despacho gobernado y jobs apagados en Railway. Medir SLA y optimalidad según escenario |
| Agentes LLM | Cuatro agentes en la base. `smart_profile.py` y `llm_client.py` corrigen la exposición de competencias previas y protegen los cambios de entrevista mientras responde el LLM. `smart_filter.py` expone métricas | Pasaporte, filtro, enriquecimiento y evaluación mediante agente estructurado | Validación local con adaptador de pruebas, aserción sobre contexto y arneses en `tools/live_eval/` | El equipo verificó Smart Profile con 61/61 y F1 1,00 sobre la base limpia de `088a27e`. Este cierre verificó también los otros tres agentes con Mistral real | Verificar el prompt v4 del candidato y repetir casos con pasaporte ya poblado |
| Pasaporte laboral | Implementado e integrado en la base | Entrevista confirmada → competencias persistidas → propuesta compatible F05. Proof alimenta historial | Validado localmente con `test_backend_final_release.py`, `test_passport_api.py` y `test_agents_llm.py` | Confirmaciones reales sobre valores que ya existían y propuestas rechazadas por el arnés. Escritura nueva y consumo live pendientes | Confirmar el recorrido completo del candidato |
| Confianza y Proof | DEF-02 extendido en `proof_routes.py`, `proof_challenges.py`, `confidence_adapter.py` y migración 013 sobre `proof_codes` | CHECKIN/OUT, ACK bilaterales, disputa, cola offline, llegada y pasaporte | Validado localmente con expiración, revocación, intento inválido, reuso, concurrencia, ámbito y reinicio | Railway ejecuta la etapa de confianza de la migración 011 | Desplegar el candidato e integrar visor QR y cola con el frontend |
| Croma | Adaptador normativo existente preservado | Consultas con referencias y degradación explícita | Validado localmente por suite de contrato y proveedor simulado | Validado en Railway con consulta real HTTP 200, estado `OK` y 4 referencias | Repetir smoke de la revisión candidata cuando se publique |
| Chat y canales | Funcionalidad existente preservada. Reserva transaccional de outbox en `jobs/outbox.py` y `integrations/core_bridge.py` | Chat persistido. WhatsApp usa adaptador y firma | Validado localmente con suites de chat, WhatsApp, voz bilingüe y ciclos de outbox. Roundtrip ElevenLabs live requiere clave local | STT real en español por chat web verificado con audio sintético. Twilio y traducción se informan como `LIVE_UNVERIFIED` y `DISABLED` respectivamente | Probar STT en criollo haitiano, TTS y WhatsApp con teléfonos autorizados |
| Simulación | F15 y artefactos de referencia conservados. What-If/F14 en rutas existentes | Dashboard indica procedencia de proyección. Los escenarios viven en su contrato propio | Validado localmente en suite F15, What-If y economía | Diagnóstico What-If autenticado, HTTP 200 | Medición de campo y autorización del apply en Railway |
| Infraestructura | Migraciones 012 y 013, readiness, marcas de ciclo y entorno documentados | Docker, SQLite y outbox periódico | Validado localmente con Docker, volumen, arranques 1→2, `primer_arranque` conservado, 13 migraciones, sesión revocada y arranque con respaldo SQLite | Salud y readiness 200 con 11 migraciones. `primer_arranque` cambió al pasar desde 10 | Verificar volumen y restauración en un redespliegue autorizado |
| Seguridad | RBAC Proof, secretos HMAC, límite persistente, versiones y expiración de ofertas bajo transacción | Sesión/CSRF, aislamiento, outbox con estado ambiguo y reuso seguro | Validado localmente con `test_api_security.py`, `test_scoping_ownership.py`, `test_concurrency.py` y nuevo gate | Sesiones por rol verificadas. Cuatro negativas de acceso del corpus aprobaron | Repetir el gate de seguridad tras desplegar el candidato |

## Evidencia ejecutada

- Regresión de la rama tras incorporar `origin/develop`. Backend **304/304**. Optimización y
  voz **83 aprobadas, 29 subtests aprobados y un fallo** en `test_live_tts_to_stt_roundtrip` por
  falta de `ELEVENLABS_API_KEY` local. Después del ajuste final de versiones en las rutas de cupos,
  la regresión dirigida de contratos, concurrencia, agentes y flujo HTTP aprobó **44/44**.
- Revisión sobre `46670df` con el control de concurrencia de entrevistas, los arneses reconciliados
  y OpenAPI. **61 pruebas dirigidas aprobadas**. Railway seguía en 11 migraciones y el OpenAPI
  desplegado aún carecía de las rutas de desafíos del candidato.
- Docker build y smoke HTTP local aprobados. Login, alta de faena, F05 tomando transporte,
  dashboard, outbox automático con canal simulado, reinicio, revocación HTTP 401 y arranque de
  una instancia nueva a partir del respaldo íntegro de SQLite.
- Upgrade aislado de 011 a 013 con idempotencia, conservación de un código Proof previo y
  claves foráneas íntegras. El checksum de 011 coincide con Railway. Se guardó una copia
  reversible de la base QA local antes de reconciliar su esquema provisional. La base tenía
  catálogo y metadatos, sin filas de operación.
- Validación autenticada de Railway y métricas de Mistral. [Informe live](VALIDACION_RAILWAY.md)
- Benchmark reproducible. [Resultados F05/F07/What-If](BENCHMARK.md)
- Evidencia histórica de Croma en Railway. [Sondeo Croma](../../archive/croma-live-validation/evidence/croma_railway_probe.json)
- Evidencia independiente incorporada de `develop`. [Corrida limpia de Mistral](../../archive/release-passport-llm/VALIDACION_MISTRAL_LIVE.md)

## Bloqueos y continuación

La validación del umbral F1 para el prompt v4 del candidato sigue abierta. Voz tiene evidencia real para STT en español
por chat. La prueba root de síntesis/transcripción requiere `ELEVENLABS_API_KEY`. WhatsApp
requiere teléfonos autorizados. La continuidad en Railway requiere observar el mismo volumen
después de un reinicio o redespliegue autorizado.

El despliegue público informa 13 migraciones, `auth_demo: OK`, optimizador y What-If en modo lectura,
y datos sintéticos (consulta del 2026-12-13). Eso no certifica por sí solo la persistencia entre
redespliegues ni cierra B-135/B-136.

- Acción manual de operación. Revisar la revisión desplegada y coordinar una demo sintética que permita
  verificar el volumen y ejecutar los casos restantes.
- Acción del agente. Repetir los 61 casos con `smart_profile.v4`, el gate HTTP y los sondeos
  correspondientes, y registrar resultados y revisión desplegada aquí.
