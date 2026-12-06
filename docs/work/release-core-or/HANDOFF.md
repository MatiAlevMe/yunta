# HANDOFF — release-core-or

**Rama local** `feat/release-core-or` · **Base** `cc281b68836db6918fbf56944b300a0bb1e526bb`  
**Python** `3.14.5` · **Estado** implementación local verificada; no integrada ni publicada.

## Resultado

- B-131: la renovación de sesiones demo ya no des-revoca credenciales legacy ni sustituye una sesión
  que cambió de tenant, actor o rol. Regresión sobre el mismo SQLite y reinicios repetidos.
- B-130: Smart Recovery procesa primero la espera ordenada por recepción afirmativa y desempate
  estable; luego acepta candidatos compatibles sin respuesta. Revalida consentimiento, disponibilidad,
  compromisos, transporte y cutoff dentro de una transacción de escritura.
- Consentimiento: el snapshot deriva `allows_contact` del opt-in persistido. La espera concede permiso
  solo para esa faena. FIFO, recuperación, despacho y ambos dispatchers del outbox comprueban el permiso;
  mensajes obsoletos se suprimen con razón auditable.
- Snapshot/F05: reglas semanales activas se expanden al construir el snapshot; ventanas materializadas
  viejas no reactivan reglas eliminadas. Se consumen competencias, pago comparable, continuidad, zonas,
  transporte y recursos compartidos. Viaje máximo sin fuente de rutas se excluye de forma segura.
- Faenas: cerrar/cancelar son transiciones versionadas; no se cancela con compromisos confirmados.
  Cambios materiales producen nueva versión inmutable y terminan ofertas/espera abiertas.
- Contratos: oferta y aceptación revalidan bajo transacción, serializan idempotencia y vinculan la
  opción de transporte propuesta con la aceptación. Se agregan rutas HTTP de cierre/cancelación.
- Migración `009_outbox_suppression.sql`: tabla aditiva para auditoría de mensajes suprimidos. No cambia
  migraciones `001–008`.

## Verificación ejecutada

Comandos en Windows PowerShell desde la raíz del worktree, con
`$env:PYTHONPATH='optimization;app/backend'`:

| Comando | Resultado |
|---|---|
| `uv run --no-project --with-requirements app/backend/requirements-dev.txt python --version` | Python 3.14.5 |
| `uv run --no-project --with-requirements app/backend/requirements-dev.txt pytest app/backend/tests -q` | `168 passed`, 13 advertencias, 143.95 s |
| `uv run --no-project --with-requirements app/backend/requirements-dev.txt pytest optimization/tests -q` | `65 passed`, 29 subtests, 1 advertencia, 30.81 s |
| `git diff --check` | Sin errores |

La suite backend cubre HTTP, migraciones, tenant/rol, límites de capacidad, concurrencia, recuperación,
outbox, preferencias y regresión. La prueba `test_upgrade_desde_schema_008_preserva_pasaporte_eventos_y_outbox`
construye una base sintética usando `001–008`, guarda filas de trabajador, Pasaporte, evento y outbox,
aplica solo `009` y confirma que los datos permanecen.

## Límites y bloqueos reales

- No se conectó ni migró una base compartida o de producción. La prueba upgrade es una copia sintética
  de schema 008; una ejecución contra un archivo existente requiere un respaldo y autorización para
  operar sobre esa base.
- ADR 0006 solo autoriza cuentas/sesiones demo y prohíbe registro autónomo. Alta pública de trabajadores
  o aprovisionamiento general de contratistas requiere contrato/ADR aprobado; no se expuso un endpoint.
- ADR 0003 D1 prohíbe que una reserva temporal consuma cupos. No se agregó estado ni semántica de reserva.
- No hay fuente contractual de tiempos/rutas de traslado. Un máximo de traslado declarado falla cerrado
  en elegibilidad hasta que se integre una fuente autorizada.
- Las banderas operacionales de ADR 0007 siguen apagadas por defecto. No se enviaron mensajes reales ni
  se consultaron APIs externas; E2E utiliza adaptadores simulados.
- F05/F07/F08/F14/F15 conservan su formulación; la suite matemática pasó. La disponibilidad de OR y
  diagnósticos está limitada por el solver determinista existente según su contrato.
- Las 13 advertencias vienen de las APIs deprecadas de Starlette/httpx en TestClient; no causaron fallos.

## Decisiones de integración y siguiente paso

- Migración 009 queda reservada para auditoría aditiva del outbox; el upgrade desde 008 fue verificado
  sin pérdida en fixture sintético.
- Antes de integrar, revisar la propiedad de `api/routes.py`, `api/schemas.py` y contratos comunes con
  coordinación, y validar el upgrade sobre un respaldo de la base destino.
- **Siguiente acción de agente:** revisar este diff y la matriz T1–T9; después preparar la integración
  solo tras autorización explícita para `develop`.
- **Siguiente acción manual:** decidir si se abre un ADR para registro/aprovisionamiento y para reservas;
  proveer una fuente de tiempos de traslado si la política debe usarse como filtro operativo.

**SHA base:** `cc281b68836db6918fbf56944b300a0bb1e526bb`  
**SHA local verificado de implementación:** `073887919e298cedf9082a0d74027323625e4ec4`.
