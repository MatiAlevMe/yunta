# HANDOFF — release-core-or

**Rama de integración** `develop` · **Base remota** `feb78180139519858835503a8007be4cf5b40e86`

**Revisión de código validada** `8b9f67fe5fc36c64e97a8617cc8f13c98ef844de`
· **Python local** `3.14.5`

## Resultado

- B-131: la renovación de sesiones demo ya no des-revoca credenciales legacy ni sustituye una sesión
  que cambió de tenant, actor o rol. Regresión sobre el mismo SQLite y reinicios repetidos.
- B-130: Smart Recovery procesa primero la espera ordenada por recepción afirmativa y desempate
  estable; luego acepta candidatos compatibles sin respuesta. Revalida consentimiento, disponibilidad,
  compromisos, transporte y cutoff dentro de una transacción de escritura.
- Consentimiento: el snapshot deriva `allows_contact` del opt-in persistido. La espera concede permiso
  solo para esa faena. FIFO, recuperación, despacho y el chat operativo comprueban el permiso.
  El outbox suprime ofertas obsoletas con razón auditable y vincula el evento con la oferta exacta.
- Snapshot/F05: reglas semanales activas se expanden al construir el snapshot; ventanas materializadas
  viejas no reactivan reglas eliminadas. Se consumen competencias, pago comparable, continuidad, zonas,
  transporte y recursos compartidos. Viaje máximo sin fuente de rutas se excluye de forma segura.
- Faenas: cerrar/cancelar son transiciones versionadas; no se cancela con compromisos confirmados.
  Cambios materiales producen nueva versión inmutable y terminan ofertas/espera abiertas.
- Contratos: oferta y aceptación revalidan bajo transacción, serializan idempotencia y vinculan la
  opción de transporte propuesta con la aceptación. Se agregan rutas HTTP de cierre/cancelación.
- La aplicación de What-If comparte una transacción entre revalidación, intervención, reoptimización,
  ofertas y registro de idempotencia. Si falla el despacho, revierte los cambios. El mismo ciclo F07
  excluye de las demás vacantes al trabajador que acaba de recibir una oferta de recuperación.
- Migración `009_outbox_suppression.sql`: tabla aditiva para auditoría de mensajes suprimidos. No cambia
  las migraciones existentes, incluida `010` del Pasaporte. Una base con `010` puede aplicar solo `009`.

## Verificación ejecutada

Comandos en Windows PowerShell desde la raíz del worktree, con
`$env:PYTHONPATH='optimization;app/backend'`:

| Comando | Resultado |
|---|---|
| `uv run --no-project --with-requirements app/backend/requirements-dev.txt python --version` | Python 3.14.5 |
| `uv run --no-project --with-requirements app/backend/requirements-dev.txt pytest app/backend/tests optimization/tests -q --tb=short` | `304 passed`, 29 subtests, 13 advertencias, 188.55 s |
| `git diff --check origin/develop HEAD` | Sin errores |
| `npm run typecheck` y `VITE_API_MODE=mock npm run build` desde `app/web` | Aprobados |
| `docker build --build-arg VITE_API_MODE=http -t yunta-core-develop:local .` | Aprobado |
| Arranque HTTP del contenedor con SQLite sintética | `/api/salud` reportó 10 migraciones. OpenAPI publicó las rutas de optimización, recuperación, What-If, simulación y chat. |
| `PLAYWRIGHT_CHANNEL=msedge npm run e2e:demo` contra el contenedor local | 15 pasos aprobados desde contextos separados. Incluye convocatoria, aceptación, espera, cancelación, recuperación, sincronización offline, revisor y límite de login. |
| HTTP autenticado en el contenedor | F05 `OPTIMAL`, cobertura 3. F07 plan de recuperación disponible. F08/F14 diagnóstico y escenario con cálculo de 41 000 unidades menores de CLP bajo supuestos sintéticos. F15, 168 corridas sintéticas con 3 réplicas y semilla 20261206. |

La prueba `test_upgrade_preserva_pasaporte_eventos_y_outbox` usa dos bases sintéticas, una con
`001–008` y otra con `001–008` y `010`. Comprueba que el upgrade preserva trabajador, Pasaporte,
eventos, outbox, revisiones de Pasaporte cuando existen y checksums. Una segunda ejecución no reaplica
migraciones.

## Límites y bloqueos reales

- El upgrade y el arranque HTTP se verificaron con SQLite sintética. La comprobación de una base
  compartida requiere respaldo y autorización para operarla.
- ADR 0006 solo autoriza cuentas/sesiones demo y prohíbe registro autónomo. Alta pública de trabajadores
  o aprovisionamiento general de contratistas requiere contrato/ADR aprobado; no se expuso un endpoint.
- ADR 0003 D1 prohíbe que una reserva temporal consuma cupos. No se agregó estado ni semántica de reserva.
- No hay fuente contractual de tiempos/rutas de traslado. Un máximo de traslado declarado falla cerrado
  en elegibilidad hasta que se integre una fuente autorizada.
- Las banderas operacionales de ADR 0007 siguen apagadas por defecto. No se enviaron mensajes reales ni
  se consultaron APIs externas; E2E utiliza adaptadores simulados.
- F05/F07/F08/F14/F15 conservan su formulación; la suite matemática pasó. La disponibilidad de OR y
  diagnósticos está limitada por el solver determinista existente según su contrato.
- Las advertencias provienen de APIs deprecadas de Starlette/httpx en TestClient.

## Decisiones de integración y siguiente paso

- La integración toma los commits propios de `feat/release-core-or` sobre el remoto actualizado.
  Conserva los cambios de Pasaporte y chat presentes en `develop`.
- **Siguiente acción de agente:** verificar salud y versión del backend remoto cuando exista un entorno
  de destino autorizado y accesible para esta revisión.
- **Siguiente acción manual:** decidir si se abre un ADR para registro/aprovisionamiento y para reservas;
  proveer una fuente de tiempos de traslado si la política debe usarse como filtro operativo.
