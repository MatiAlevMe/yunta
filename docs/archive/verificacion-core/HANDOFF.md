# HANDOFF — verificacion-core

> Máximo ~175 líneas. No es bitácora.

**Slug:** `verificacion-core` · **Actualizado:** `2026-12-06` · **Sesión:** auditoría cruzada y correcciones
**Rama / base:** `fix/verificacion-core` → `develop` · **Repositorio:** `yunta`

## Objetivo

Contrastar el código del núcleo con la documentación que lo describe, corregir las discrepancias y dejar
la suite y el entorno de pruebas reproducibles. El P0 continúa congelado.

## Estado actual

- **Git:** integrado en `develop` y publicado en `origin/develop` (`4ce97b3`). La rama local
  `fix/verificacion-core` conserva el historial del trabajo.
- **Auditoría:** cerrada. Cuatro frentes en `AUDITORIA.md`: dominio, API/seguridad, configuración y
  despliegue, frontend/guion.
- **Correcciones:** seis defectos de severidad A resueltos con prueba, más dos de recuperación.
- **Documentación:** `ROADMAP.md` sin afirmaciones de progreso y handoff de `mvp-cuadrillas` corregido.
- **Pendiente inmediato:** reconciliar `INTEGRACION_BACKEND.md`, `app/backend/README.md` y `.env.example`
  (B-132) y decidir la voz del despliegue (B-129).
- **Pendiente de autorización:** push a `develop`; cambiar variables en Railway.

### Estado por fase

| Fase | Estado | Nota |
|---|---|---|
| T1 · Arranque del slug | Hecho | Rama, plan, handoff e índice |
| T2 · Auditoría cruzada | Hecho | `AUDITORIA.md` con severidad y `archivo:línea` |
| T3 · Entorno y suite | Hecho | Entorno limpio verificado con `requirements.txt` de la raíz |
| T4 · Documentación de estado | Hecho | Roadmap y handoff del MVP |
| T5 · Defectos de código | Parcial | Corregidos los de seguridad y de espera; quedan tres abiertos |
| T6 · ElevenLabs | Bloqueado | Requiere cambiar variables en Railway |
| T7 · Cierre y traspaso | Hecho | Este handoff y el backlog |

### Deudas con fecha

| Deuda | Revisión | Responsable | Criterio de cierre |
|---|---|---|---|
| B-129 · Voz activa contra D23 | Antes de la demo | Responsable de canal | Bandera apagada o autorización registrada |
| B-130 · Segundo nivel de recuperación | Después de la demo | Backend y recuperación | Compatibles sin respuesta reciben la vacante |
| B-131 · Revocación de sesiones legacy | Antes de operar fuera de demo | Backend | Revocar sobrevive al reinicio |
| B-132 · Contrato y variables | Antes de entregar a terceros | Backend y documentación | Contrato, README y `.env.example` coinciden con el código |

## Completado en esta sesión

- `AUDITORIA.md` con el resultado de los cuatro frentes, lo consistente y lo no verificado.
- Un trabajador ya no ve asignaciones ajenas en `/api/demo/faenas` ni en el detalle de la faena.
- Proof y evaluaciones exigen propiedad: un `WORKER` no opera la asignación de otra persona; un
  `CONTRACTOR` solo las de sus faenas.
- El ACK del trabajador exige sesión de trabajador, así que `VERIFIED_BILATERAL` no se puede fabricar
  desde una sola sesión.
- `X-Demo-Access` deja de autenticar con `DEMO_MODE=false` (ADR 0006 D5).
- El extractor LLM real del equipo (Mistral) sustituyó la corrección temporal: la extracción informa
  proveedor, modelo y traza en vez de declarar una asistencia inexistente.
- Una oferta de recuperación vencida o bloqueada devuelve la vacante a `OPEN` y la espera a
  `EN_ESPERA`; declinar la retira (`RETIRADA`).
- Suite completa reproducible desde un entorno nuevo: **224 passed, 6 deselected, 29 subtests** sobre
  `develop` integrado.
- `app/backend/README.md`, `.env.example` y `.gitignore` reconciliados con el código; comando único de
  pruebas documentado y guía de demo con la URL pública y sus límites (B-132 parcial).
- Incidente 502 del despliegue diagnosticado y corregido: el cargador de `.env` asumía la profundidad del
  repositorio. Hotfix `a26b9d3` publicado en `develop`; el servicio volvió a 200.
- Correcciones integradas en `develop` (`4ce97b3`) y desplegadas: el despliegue responde 200 con 8
  migraciones. En el merge se conservó el `assert_proof_access` del equipo y se retiró el chequeo
  duplicado del borde.
- Backlog con B-129 a B-135.

**No se tocó:** interfaz web, integraciones de canal, dominio de compatibilidad, política FIFO, migraciones
ni la base del despliegue.

## Verificación real

| Verificación | Resultado |
|---|---|
| Entorno limpio (`python3.14 -m venv`, `pip install -r requirements.txt`) | Instalación correcta |
| `pytest app/backend/tests optimization/tests tests/test_voice.py -k "not live"` | **224 passed**, 6 deselected, 29 subtests, 30,0 s (`develop` integrado) |
| `pytest app/backend/tests` (incluye 5 pruebas nuevas de aislamiento) | **147 passed** |
| `compileall app/backend/yunta` | Exit 0 |
| `/`, `/api/salud`, `/api/ready` del despliegue | 200, 200, 200; 7 migraciones; canal `simulated`; voz `configured_not_probed` |
| `git status` | Sin cambios sin commitear tras el cierre |

**No verificado:** canal real de WhatsApp, voz en vivo, prototipo en navegador, demo ensayada, Croma,
validación con usuarios, piloto e impacto. Tampoco el panel de Railway ni los seis usuarios demo de
producción.

## Problemas conocidos y bloqueos

1. La voz sigue activa por decisión registrada en `ADR 0008`; falta la prueba en vivo (B-124) con
   `VERIFY_VOICE_PROVIDER=true` para pasar de `configured_not_probed` a `LIVE_TESTED`.
2. La recuperación solo considera la lista de espera; no llega a compatibles sin respuesta (B-130).
3. Las sesiones legacy de demo se reactivan en cada arranque (B-131).
4. `INTEGRACION_BACKEND.md` describe estados, rutas y ejemplos que no coinciden con el código (B-132).
5. `origin/feat/full-backend-integration` existe en el remoto con dos commits fuera de `develop`; las
   ramas locales `docs/frontend-mvp-cierre` y `docs/railway-repunte` tienen un commit sin integrar.
6. El historial de Git conserva identidades con correo `gmail.com` (B-133).
7. El E2E no prueba la recarga realmente sin red (B-134).
8. La base no persiste entre despliegues: el redespliegue del 11:23 la recreó (B-135).
9. El desarrollo de `develop` avanzó con Twilio, pasaporte laboral y un extractor LLM real; el hallazgo
   A-05 de la auditoría quedó superado y su corrección temporal se descartó en el merge.

## Siguiente acción

`[manual: usuario]` — Ninguna dentro del slug. Verificar la voz en vivo queda en `BACKLOG.md` B-124.

`[agente]` — Ninguna.

## Criterios de aceptación pendientes

- [x] Rama local y slug con plan y handoff propios.
- [x] Informe de auditoría con hallazgos y severidad.
- [x] Defectos de seguridad de la API corregidos con prueba.
- [x] `ROADMAP.md` sin afirmaciones de progreso.
- [x] Handoff de `mvp-cuadrillas` corregido contra el código y el despliegue.
- [x] Entorno de pruebas reproducible desde un clon limpio.
- [x] Voz del despliegue registrada como excepción en el ADR 0008.
- [ ] Segundo nivel de recuperación (B-130).
- [ ] Contrato y variables reconciliados (B-132).
- [ ] ElevenLabs verificado en vivo o declarado bloqueado con causa.

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md y docs/work/verificacion-core/HANDOFF.md, PLAN.md y AUDITORIA.md.
Acción manual: decidir la voz del despliegue (VOICE_ENABLED) en Railway.
Acción de agente: reconciliar INTEGRACION_BACKEND.md, app/backend/README.md y .env.example (B-132).
Mantén el P0 congelado. No toques app/web/ ni integrations/ sin coordinación con sus responsables.
Si el prompt y el handoff discrepan, manda el handoff. Confirma la acción manual antes de ejecutar.
```

## Cierre

- **Cerrado:** 2026-12-06. Auditoría, correcciones y suite reproducible integradas en `develop` y
  desplegadas; el objetivo del slug está cumplido.
- **Deuda trasladada a `BACKLOG.md`:** B-124 (voz en vivo), B-130 (recuperación de segundo nivel) y
  B-132 (reconciliar `INTEGRACION_BACKEND.md`). Ninguna bloquea el P0.
- **Rama local:** `fix/verificacion-core`. Su borrado requiere autorización explícita.
- **No se reabre:** volver sobre el contrato o la política de recuperación exige un slug nuevo.

## Referencias

- Plan: [`PLAN.md`](PLAN.md) · Auditoría: [`AUDITORIA.md`](AUDITORIA.md)
- Reglas y mapa: [`AGENTS.md`](../../../AGENTS.md), [`docs/README.md`](../../README.md)
- Fases: [`docs/ROADMAP.md`](../../ROADMAP.md)
- Decisiones: ADR 0002, 0003, 0004, 0006 y 0007 en [`docs/decisions/`](../../decisions/)
- Slug del MVP: [`docs/work/mvp-cuadrillas/`](../../work/mvp-cuadrillas/)
- Guías: [`integracion-backend`](../../guides/integracion-backend.md),
  [`verificacion-api`](../../guides/verificacion-api.md),
  [`canal-whatsapp-live`](../../guides/canal-whatsapp-live.md)
