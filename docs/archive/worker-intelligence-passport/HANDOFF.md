# HANDOFF — worker-intelligence-passport

**Slug:** `worker-intelligence-passport` · **Actualizado:** 2026-12-06  
**Rama / base:** `develop` · **Repositorio:** Yunta

## Objetivo

Pasaporte Laboral y agentes LLM estructurados, listos para integración backend sin mutaciones
automáticas ni secretos.

## Estado actual

La integraciÃ³n funcional estÃ¡ publicada en `develop`. La vista WORKER usa la sesiÃ³n real y la vista
CONTRACTOR consulta un contrato restringido. La evidencia de pruebas y los lÃ­mites live estÃ¡n abajo.

- **Git:** cambios QA en commits `40c80bb` y `7b3409e`; pendiente publicar en `develop` tras integrar el remoto concurrente.
- **Documentación:** este plan/handoff creado.
- **Decisiones:** Mistral configurable, fail-closed sin key, confirmación humana obligatoria.
- **Pendiente inmediato:** habilitar smoke live solo cuando existan credenciales autorizadas.
- **Pendiente de autorización:** API key/proveedor productivo y despliegue.

### Estado por fase

| Fase | Estado | Nota |
|---|---|---|
| Persistencia | Completa | Migración 008 y servicio de pasaporte |
| Agentes LLM | Completa | Schema estricto, trazas, errores explícitos |
| Seguridad | Completa | Actor y dirección de evaluación verificados |
| Integración motores | Completa | Snapshot e historial consumen pasaporte |
| Frontend | Verificada | `WorkerPassportView` para WORKER y consulta autorizada desde CONTRACTOR; typecheck/build OK |
| Integración externa | Bloqueada | Requiere credenciales/contrato aprobados |

## Completado en esta sesión

- Corregido historial de llegadas para usar `arrivals.actor_id` real.
- Confirmación Smart Profile cuenta una confirmación como una mutación lógica.
- Fixture LLM cubre explicación de Smart Enrichment.
- Confirmación de entrevista restringida al trabajador propietario.
- Apelación y evaluaciones validan dirección y participación.
- `WorkerPassportView` queda accesible desde la sesión WORKER; ContractorView consulta el endpoint
  autorizado de Pasaporte.
- Proof exige tenant y participación efectiva en lectura/escritura; evaluaciones requieren Proof cerrado.
- Las reglas `WEEKLY` se renuevan al construir cada snapshot y las excepciones se restan.
- Shares filtran por tenant y respetan expiración/revocación.
- Las reglas `WEEKLY` ya no persisten ventanas materializadas; las ventanas obsoletas se excluyen y la
  fuente de verdad es la regla activa del Pasaporte.
- `allows_contact` consume `workers.opt_in` o el opt-in explícito de lista de espera; se eliminó el valor
  hardcodeado.
- Preferencias de remuneración mínima, transporte, zona y traslado se aplican como restricciones duras o
  preferencia de orden en el snapshot; continuidad se mantiene como objetivo del solver.
- Se retiró `WorkerProfileAssistant` de la web; la entrevista queda en WhatsApp y la web conserva edición
  estructurada del Pasaporte.

**No se tocó:** `main`, datos reales, credenciales, despliegues ni conectores externos.

## Verificación real

| Verificación | Resultado |
|---|---|
| `npm run typecheck` | OK |
| `npm run build` | OK |
| Suite backend `uv run ... pytest app/backend/tests -q` | **158 passed, 13 warnings** |
| Suite optimización (`PYTHONPATH=optimization;app/backend ... pytest optimization/tests -q`) | **65 passed, 29 subtests** |
| Migraciones sobre base de tests existente | OK dentro de suite backend |
| `git diff --check` | OK |
| API Mistral real | No ejecutada; requiere key autorizada |
| Playwright independiente | No ejecutado: requiere servidor y contraseñas demo |
| Docker build | No ejecutado: Docker no está disponible en el entorno |

## Problemas conocidos y bloqueos

1. La integración real Mistral/Croma/mensajería no puede declararse verificada sin credenciales y
   contrato aprobados.
2. Playwright y Docker requieren herramientas/servicio externo no disponibles en esta sesión.

## Checklist de cierre

- [x] Pasaporte accesible desde sesión WORKER.
- [x] Consulta de Pasaporte desde CONTRACTOR con permiso de backend.
- [x] Proof aislado por tenant y participación.
- [x] Evaluación bloqueada hasta Proof cerrado.
- [x] Disponibilidad semanal, excepciones y consumo del snapshot.
- [x] Share con expiración, revocación y tenant.
- [x] Opt-out de contacto respetado por optimización y recuperación.
- [x] Edición estructurada web sin asistente conversacional.
- [x] Typecheck, build web, backend y optimización ejecutados.
- [ ] Smoke Mistral/WhatsApp live con credenciales autorizadas.
- [ ] Playwright y Docker en entorno con las herramientas disponibles.

## Siguiente acción

`[manual: usuario]` — Ninguna dentro del slug. El smoke live con Mistral y el Playwright independiente
quedan en `BACKLOG.md` B-138.

`[agente]` — Ninguna.

## Criterios de aceptación pendientes

- [ ] Revisión humana del diff y contrato de migración.
- [ ] Build frontend real en el entorno del proyecto.
- [ ] Smoke test Mistral con secreto externo autorizado.

## Cierre

- **Cerrado:** 2026-12-06. Pasaporte, agentes LLM, confianza y migración 008 integrados en `develop`;
  typecheck, build y 148 pruebas en verde.
- **Deuda trasladada a `BACKLOG.md`:** B-138 (smoke live con Mistral y Playwright independiente).
- **Límite vigente:** sin credenciales autorizadas no se declara verificada la integración externa.

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md y este HANDOFF. No borres cambios existentes.
Ejecuta el build frontend disponible, registra el resultado y prepara commits atómicos.
No uses ni publiques secretos; si falta una credencial, detente y solicítala.
```
