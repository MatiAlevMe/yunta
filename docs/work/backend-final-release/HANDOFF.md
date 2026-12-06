# Handoff del cierre técnico del backend

Rama local `fix/ultimoms-fixes-definito`, creada desde `origin/develop` en `18cc436`.
El candidato está en revisión local. La guía de API cubre DTO, permisos y procedimientos.
[Contrato para frontend](../../BACKEND_FINAL_RELEASE.md)

## Matriz de entrega

| Subsistema | Implementación | Integración | Pruebas | Validación live | Pendientes |
|---|---|---|---|---|---|
| Backend transaccional | DEF-04 y DEF-03 implementados en `services/{faenas,transport,dashboard,assignments}.py` y rutas/DTO | Transporte enlazado con ofertas, términos, historial, F05, F07 y dashboard | Validado localmente con faena y ruta creadas por HTTP, última plaza concurrente, recuperación y CSV. `test_backend_final_release.py` y `test_release_qa_gate.py` | Salud de revisión previa accesible. Validación de la revisión candidata pendiente | Revisar e integrar con autorización |
| Motores matemáticos | F05 usa una solución inicial factible en `optimization/yunta_opt/solver.py`; F07 comparte elegibilidad de lectura y escritura | Propuesta F05, despacho gobernado, FIFO, recuperación y What-If consumen el snapshot | Validado localmente en suite y benchmark. 36 muestras por revisión con 0 violaciones. Mediana en estrés 7→644, FIFO 624 | F05/F07 y What-If autenticados pendientes | Certificación de óptimo y SLA comercial según escenario y presupuesto |
| Agentes LLM | Cuatro agentes implementados en la base. Ajustes de verificación en `tools/live_eval/runner.py` y `railway_smoke.py` | Pasaporte, filtro, enriquecimiento y evaluación mediante agente estructurado | Validado localmente con adaptador de pruebas. Corpus leído por `--dry-run`: 61 casos, 57 en español y 4 en criollo haitiano | 0 casos live ejecutados durante este cierre. Credencial de API de la demo ausente en la sesión | Ejecutar corpus y smoke autorizados, medir F1, forma, persistencia, costo, tokens y latencia |
| Pasaporte laboral | Implementado en la base y conservado | Entrevista confirmada → competencias persistidas → propuesta compatible F05. Proof alimenta historial | Validado localmente con `test_backend_final_release.py`, `test_passport_api.py` y `test_agents_llm.py` | Pendiente de ejecución con Mistral real | Confirmar el flujo desplegado |
| Confianza y Proof | DEF-02 implementado en `proof_routes.py`, `proof_challenges.py`, `confidence_adapter.py` y migración 012 | CHECKIN/OUT, ACK bilaterales, disputa, llegada y pasaporte | Validado localmente con expiración, revocación, intento inválido, reuso, concurrencia, ámbito y reinicio | Candidato aún sin despliegue autorizado | Integrar la cola y el visor QR del frontend con el nuevo contrato |
| Croma | Adaptador normativo existente preservado | Consultas con referencias y degradación explícita | Validado localmente por suite de contrato y proveedor simulado. Referencia previa de Railway con HTTP 200 y 5 referencias | `/api/salud` informa Croma activo. Revalidación autenticada pendiente | Ejecutar la consulta real y verificar referencias |
| Chat y canales | Funcionalidad existente preservada. Reserva transaccional de outbox en `jobs/outbox.py` y `integrations/core_bridge.py` | Chat persistido. WhatsApp usa adaptador y firma | Validado localmente con suites de chat, WhatsApp, voz bilingüe y ciclos de outbox. Roundtrip ElevenLabs live falló por falta de clave | Railway informa voz y Twilio `LIVE_UNVERIFIED`; traducción `DISABLED` | Probar voz `es`/`ht` y WhatsApp con dispositivos autorizados |
| Simulación | F15 y artefactos de referencia conservados. What-If/F14 en rutas existentes | Dashboard indica procedencia de proyección. Los escenarios viven en su contrato propio | Validado localmente en suite F15, What-If y economía | What-If en modo de lectura declarado por salud previa. Ejecución autenticada pendiente | Medición de campo y autorización del apply en Railway |
| Infraestructura | Migraciones 011 y 012, readiness, marcas de ciclo y entorno documentados | Docker, SQLite y outbox periódico | Validado localmente con Docker, volumen, arranques 1→2, `primer_arranque` conservado, 12 migraciones, sesión revocada y copia SQLite íntegra | Salud y readiness 200 en Railway con 10 migraciones. Persistencia entre redespliegues pendiente | Verificar volumen, respaldo y restauración en Railway |
| Seguridad | RBAC Proof, secretos HMAC, throttling persistente, verificación de versiones y agotamiento de ofertas bajo transacción | Sesión/CSRF, aislamiento, outbox con estado ambiguo y reuso seguro | Validado localmente con `test_api_security.py`, `test_scoping_ownership.py`, `test_concurrency.py` y nuevo gate | Railway respondió 401 sin sesión en capacidades | Auditoría autenticada y prueba live tras desplegar |

## Evidencia ejecutada

- Suite completa de backend, optimización y voz con Python 3.14.5 y los requirements versionados.
  **346 aprobadas, 29 subtests aprobados y 1 fallo**, `test_live_tts_to_stt_roundtrip`, por falta
  de `ELEVENLABS_API_KEY`. Las pruebas existentes permanecen en la suite.
- Docker build y smoke HTTP local aprobados. Login, alta de faena, F05 tomando el transporte,
  dashboard, outbox automático con canal simulado, reinicio, revocación HTTP 401 y
  `PRAGMA integrity_check` y `foreign_key_check` aprobados en copia de SQLite.
- Railway, URL autorizada por el usuario. `/api/salud` OK y `/api/ready` ready, 10 migraciones,
  `arranques=1`, primer y último arranque iguales, Croma activo, F05 y What-If de lectura,
  recuperación FIFO activa, salida HTTPS a Meta alcanzable con HTTP 400 y cero hits del webhook.
  `/api/capabilities` requiere autenticación. Esta evidencia describe el despliegue previo.
- Benchmark reproducible. [Resultados F05/F07/What-If](BENCHMARK.md)
- Evidencia histórica de Croma en Railway. [Sondeo Croma](../croma-live-validation/evidence/croma_railway_probe.json)

## Bloqueos y continuación

La URL pública carece de sesión autorizada accesible desde esta ejecución. El arnés live exige
`DEMO_ACCESS_CODE` para las cuentas sintéticas. La prueba real de voz requiere
`ELEVENLABS_API_KEY`, y el canal requiere números de prueba autorizados. La persistencia en
Railway requiere observar el mismo volumen tras un reinicio o redespliegue autorizado. Los ADR
y las banderas de operación conservan el estado del servicio.

- Acción manual de operación. Facilitar el origen seguro de las credenciales sintéticas y una
  asignación de prueba, y coordinar autorización para verificar el volumen y redesplegar.
- Acción del agente. Ejecutar los arneses autorizados, corregir y repetir los casos afectados, y
  registrar resultados y revisión desplegada aquí.
