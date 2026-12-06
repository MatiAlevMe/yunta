# 17 — Integración, pruebas, entrega y estrategia de jurado

**Documento transversal de propuesta.** No sustituye `AGENTS.md`, ADR 0002 ni plan vigente. No modificar GitHub sin la tarea/autoridad correspondiente. No lanzar proveedor real, CI ni dependencias sin autorización. Objetivo: evitar integración tardía, código duplicado y claims sin evidencia.

## 1. Secuencia técnica y coordinación de agentes

Antes de escribir código: comprobar `git status`, `git branch --show-current`, `git log -1`, árbol actual, `AGENTS.md`, `docs/README.md`, ADR/planes y voz existente. Si el paquete diverge de código reciente, reportar diff y reconciliar. Aprobar ADR de ampliación y stack, contratos 01, owners, feature flags y criterios de demo. No intentar sobreescribir `voice/` ni imponer stack nuevo a agentes que ya avanzaron. Preservar ramas y trabajo ajeno. Roles sugeridos, no personas asignadas: integrador/backend, agentes/Croma, optimización/simulación, voz/canales, frontend/QA.

| Gate | Entrega vertical | Features | Salida verificable |
|---|---|---|---|
| G0 | ADR/contrato y fixture compartido | 01, 17 | schema, OpenAPI candidato, estados y claves acordadas |
| G1 | Estado consistente | 03, 04, 06 | DB, A/B, oferta/aceptación/cancelación, carreras pasan |
| G2 | Canal y panel mínimo | 02 texto, 11 | 2 teléfonos y actualización de DB; fallback declarado |
| G3 | Motor y recuperación | 05, 07 | fixture exacto, reemplazo explícito, cero violaciones |
| G4 | What-If ejecutable | 08 | simular, aplicar con versión, convocar y aceptar |
| G5 | Evidencia experimental | 15 | B0/B1/B2, seeds y resultados reales de simulación |
| G6 | Extensiones de alto impacto | 13, 14, 16 | jornada bilateral + economía + captura offline, sin romper núcleo |
| G7 | Confianza y cierre | 09, 10, 12, 02 voz | cita real si disponible, evaluación, CSV, audio real si probado |
| G8 | Freeze y demo | todos integrados | E2E repetible, matriz claim→prueba, rollback de flags |

Orden de desarrollo paralelo: backend inicia G1; optimización implementa función pura y fixture desde G0; canales usa adaptador fake y módulo voz existente sin esperar DB; frontend implementa componentes sobre OpenAPI/fixture tipado, reemplaza mock antes de demo; agentes implementan extracción estructurada y adapter Croma no bloqueante. Simulación puede empezar con baseline y solver puro; medir al integrar políticas. F16 captura offline básica se integra con G1–G2 si está en P0, F13 amplía cierre bilateral después. G6–G7 se activan por tiempo y autorización, no sacrificar A por extras. No hay estimación de horas garantizada; si algo falla, reducir alcance de pitch y feature flag, no invariantes.

## 2. Fixture común y escenarios de demo

Un tenant T_DEMO, contratista C01 y W01–W10 (aliases, sin teléfonos/documentos reales), timezone `America/Santiago`, moneda CLP, misma fecha operativa y reloj controlable SOLO entorno demo. Dos fixtures independientes, porque demostrar óptimo y desbloqueo What-If no exige mismo estado artificial:

- `optimality`: A/B cap=2, W01–W02 compatibles ambas, W03–W04 solo A, prueba F05 de 4/4. Sin reservas previas.
- `live_demo`: A cap=2, B cap=3, misma franja; W01/W02 aptos A/B, W03/W04 aptos A, W05 espera A, W06 apto B sin parada norte, W07 apto B y W08–W10 no disponibles/transportes diversos. Ajustar tabla explícita de compatibilidad para que B tenga exactamente 2 candidatos potenciales después de compromisos y +1 con parada norte; no asumirlo solo por descripción. Integrador fija tabla definitiva, comprueba solver y guarda fixture versionado. Al comienzo de demo A tiene una confirmación y última plaza; B déficit por transporte; una cancelación válida permite W05, luego What-If W06. Probar trazado de eventos y que no se roba trabajador de B. No hardcodear resultados en frontend.
- `proof_demo`: asignación confirmada y jornada sintética previa o reloj demo explícito de checkin/out. Nunca afirmar que una jornada real de 9h se hizo durante demo; mostrar registro bilateral sobre escenario synthetic. Economía usa números declarados/fixture etiquetados. B0/B1/B2 lee artefacto de corrida previa reproducible, no cifras incrustadas.

Reinicio seguro `POST /api/demo/reset` candidato, solo `DEMO_MODE=true`, DB/namespace exclusivo y auth de operador, confirmación explícita, idempotente; en producción endpoint no montado. Deshabilitar envío de mensajes durante reset y descartar outbox antiguo por demo_run_id, no enviar a terceros. Si un servicio externo no puede reiniciarse, aislar correlaciones y reportar. Dos estados sucios distintos → mismos datos lógicos (excluir timestamps técnicos), sin eventos/cupos/colas de anterior corrida. No hacer migraciones destructivas ni wipe de DB real. Preparar fallback de reinicio local probado.

## 3. Matriz de evidencia y congelamiento

| Claim | Evidencia mínima requerida | Feature/test |
|---|---|---|
| «Interactúa sin instalar app por mensajería» | 2 teléfonos, ida/respuesta/commit, proveedor real | F02 A09 |
| «Publica por audio» | audio sintético/real autorizado → STT real → draft → publicar, condiciones correctas | F02 A01/A02/A08 |
| «Optimiza globalmente» | fixture adversarial, solución exacta o status honesto, comparación local | F05 |
| «No sobrecupo ni doble compromiso» | DB con conexiones concurrentes y reporte de invariantes | F06 C01/C02/C07 |
| «Recupera vacantes» | cancelar → reservar → aceptación explícita y panel | F07 R01 |
| «No viaja sin confirmación» | mensaje inequívoco y estado persistido | F06 C12; afirmar aviso, no viaje realmente evitado |
| «What-If ejecutable» | simular sin efectos → aprobar → cambio → oferta → aceptación | F08 W01/W10 |
| «Rentabilidad estimada» | entradas declaradas, cálculo y sensibilidad reales | F14 EC01/EC02 |
| «Mide jornadas validadas bilateralmente» | checkin/out, 2 ACK, disputa/corrección y KPI | F13 Y01/Y08 |
| «Captura offline» | modo avión, cierre, sync único | F16 O01/O02 |
| «Cita normativa» | respuesta proveedor real y cita/fuente/fecha comprobadas | F09 T01 |
| «Confianza por hechos» | agregados reales del fixture, denominador, anonimato y límites | F10 E04/E05 |
| «Exporta listado» | descargar CSV y parsear contra DB | F12 X01 |
| «Impacto cuantitativo simulado» | corrida reproducible, seeds, datos crudos, IC y límites | F15 |

Crear `evidence_manifest` (fuera de Git si contiene datos sensibles): claim_id, test_id, commit, environment, executed_at, result PASS/FAIL/NOT_RUN, artifact_path, provenance, limitations. No marcar PASS sin ejecutar. Tests unitarios no sustituyen E2E. Quitar claim de pitch si FAIL/NOT_RUN; si es roadmap, rotular futuro. Concurrencia, seguridad, idempotencia, reversibilidad y consistencia son gates no negociables. Evaluación oficial no disponible; rúbrica del plan táctico es referencia. No prometer 94/97 puntos.

## 4. Pruebas end-to-end y no funcionales

- E2E1: reset → contratista crea/pública A/B → motor propone → canal real → trabajador confirma → recibo/panel coherentes.
- E2E2: dos respuestas simultáneas última plaza, solo una confirmación; perdedor espera/aviso, alternativa B opcional; no sobrecupo ni doble compromiso.
- E2E3: cancelación legítima, recuperación F07, nueva aceptación; reintentos/webhooks duplicados no duplican.
- E2E4: déficit transporte, simular, no mutar, aprobar, nueva oferta, aceptación; comparar estado antes/después, economía opcional.
- E2E5: Proof checkin/out y 2 ACK, contador +1; disputa reduce contador; modo avión/sync único.
- E2E6: Croma/voz caen, fallback texto, núcleo funciona; no inventar cita/transcripción ni entrega.
- E2E7: reset desde estado sucio y replay de evento antiguo; fixture limpio.
- E2E8: RBAC/tenant, firma webhook, replay, idempotencia, CSV injection, rate limit, payload malicioso, secretos ausentes.
- E2E9: B0/B1/B2 local desde config congelada, resultados raw y gráfico reproducibles; etiquetas synthetic en todas pantallas.
- E2E10: accesibilidad, mobile, errores/estado stale, revisión de carga cognitiva; probar usuario de terreno si autorizado, no declarar validado por QA interno.

Comandos candidatos: `python -m pytest -q` (confirmar entorno y tests; live opt-in según código existente, no ejecutarlo sin credenciales/autorización), comandos de lint/build según stack aprobado, CLI simulación F15, smoke proveedor manual; documentar versiones y resultados. No inventar comandos existentes. Registrar duración y performance local p50/p95 de API y solver, presupuestos propuestos (UI responde rápido, procesamiento externo async, solver demo ideal <2s) como objetivos, no benchmarks logrados. Si hay timeout, mostrar estado honesto y recuperar.

## 5. Demo de 90 segundos (orden de valor)

Propuesta adaptable a tiempo real: 0–10 s dolor y objetivo jornadas; 10–25 s oferta por audio/texto real + condiciones; 25–45 s motor multifaena y cupo/no viaje; 45–58 s cancelación y reemplazo aceptado; 58–73 s What-If con aplicación y economía estimada; 73–82 s evidencia Proof/simulación en tarjeta compacta; 82–90 s resultados reproducibles y cierre. Si una acción externa tarda, usar recorrido estable probado o grabación de una ejecución real identificada como respaldo, no mock presentado como vivo. Separar pitch de demo según bases efectivas. No dedicar 80% a pantallas de administración; mostrar cambio de estado y efecto observable. Croma/evaluación/CSV como soporte, no sacrificar motor por completar checklist.

Narrativa propuesta: «Yunta coordina cupos antes de viajar, optimiza cobertura de múltiples faenas y recupera vacantes. Simula acciones para desbloquear demanda, estima su conveniencia económica bajo supuestos y registra jornadas realizadas con confirmación bilateral». Retirar cláusulas no verificadas. Impacto real requiere piloto, entrevistas y fuentes sectoriales verificadas por separado. No afirmar exclusividad competitiva ni formalización legal.

## 6. Protocolo de entrega por agente

Cada agente entrega: archivos tocados y responsabilidades, divergencias con contrato, cambios de schema/API/eventos, instrucciones reproducibles, pruebas ejecutadas y fallidas/no ejecutadas, evidencia sintética, riesgos y bloqueos, dependencias nuevas propuestas/justificadas, feature flags, siguiente acción y commit/rama si autorizado. Commits atómicos y revisión de integrador, actualización de handoff del slug autorizado, sin force-push ni `main`. Si el usuario solo pide especificación, no crear ramas ni escribir repo. No marcar feature lista por existir carpeta o pantalla. La entrega final congela un conjunto verificable y conserva límites.
