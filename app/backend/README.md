# app/backend — backend del MVP

Python 3.14 + FastAPI + SQLite (`sqlite3` estándar), según el ADR 0003. Datos sintéticos de demo.

Estado actual: H1–H3. Contratos (`yunta/contracts/`), migraciones con checksum
(`yunta/persistence/migrations/`), invariantes I1–I8, *country packs* `cl` y `lab`, servicios de
dominio (`yunta/services/`), API demo con permisos (`yunta/api/`), idempotencia, outbox persistente,
jobs y registro de puertos (`yunta/jobs/`, `yunta/integrations/`). Faltan el recorrido E2E con
fixtures y reset (H4), el OpenAPI congelado (H5) y el cierre (H6).

## Ejecutar en local (desde `app/backend`)

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest -q tests
.venv\Scripts\python -m uvicorn yunta.main:app --port 8000
```

En macOS o Linux, reemplazar `.venv\Scripts\` por `.venv/bin/`.

## Migraciones

Al arrancar la aplicación se aplican las migraciones pendientes de
`yunta/persistence/migrations/` en una transacción cada una. `schema_migrations` guarda versión,
checksum y fecha; si el checksum de una migración aplicada cambia, el arranque falla. Reaplicar es
seguro y no reejecuta ni resembra datos.

## Pruebas del Core

- C01: arranque, reinicio y migraciones aplicadas y repetidas.
- C02–C04, C07–C09, C13, C22 y C23: cupos, FIFO, recuperación, compatibilidad y transporte.
- C05: SQL directo inválido rechazado por los triggers I1–I8, con rollback completo.
- C06: misma clave idempotente devuelve el mismo resultado; otra carga devuelve 409.
- C10/C11: outbox sobrevive al reinicio; envío ambiguo queda `UNKNOWN` y no se reintenta a ciegas.
- C12/C21: auth demo por rol/tenant, actor del payload rechazado y voz/estáticos no montados.
- C14/C15: llegada única por época; reset desde estados sucios y base no demo intacta.
- C16: *country pack* `lab` (UTC, DST, `XTS`) y `cl`, sin hardcode de Chile.
- C17/C18: puertos reemplazables; capacidad deshabilitada, timeout y resultado inválido dan error tipado.
- C19/C24: OpenAPI con IDs únicos, auth documentada, rutas futuras separadas y extensiones conformes.
- C20: recorrido E2E de dos faenas, cancelación, recuperación, llegada y panel.

`pytest -q tests` cubre además `/api/salud` y la persistencia entre arranques.

## Demo: reset, inspect y smoke

```bash
python -m yunta.demo --db data/demo.sqlite reset --yes
python -m yunta.demo --db data/demo.sqlite inspect
python -m yunta.demo --db data/demo.sqlite smoke
```

`reset` exige `DEMO_MODE=true`, una base llamada `demo.sqlite` y `--yes`; deja 9 trabajadores y las
faenas A/B con una época nueva. `smoke` sale con 1 si una invariante se viola. No hay endpoint HTTP de
reinicio.

## API demo

Las rutas viven bajo `/api`; el contrato es `/openapi.json` (Swagger en `/docs`). No hay autenticación
de producción: la demo usa una fila en `sessions` y el encabezado `X-Demo-Access`; sin fila vigente la
respuesta es 401 y un rol sin permiso recibe 403. El actor sale de la sesión, nunca de un campo del
payload. `/api/voice/*` y `/static/audio` no se montan (D23). `/api/capabilities` lista los puertos
disponibles y separa las funciones futuras.

## Extensiones

`yunta/contracts/extensions.py` define `ExtensionManifest` (versión de contrato `1.0`) y
`register_extension`. Un adaptador debe implementar `available()` y el método de su capacidad. Ejemplo:
`examples/example_extension.py`. Guía: `docs/guides/integracion-backend.md`. C24 verifica el registro.

## Outbox, jobs y puertos

Los avisos se guardan en `outbox` dentro de la misma transacción del estado y se despachan después
con un canal (simulado en demo). El estado del proveedor no confirma cupos. `jobs.run_once` ejecuta
expiración, recuperación y despacho. Los puertos de optimizador, perfil, canal, fuente y voz están
deshabilitados por defecto y se reemplazan por registro, sin editar el Core.

## Variables de entorno

| Variable | Por defecto | Uso |
|---|---|---|
| `DATABASE_PATH` | `data/demo.sqlite` (`/data/demo.sqlite` en Docker) | Base SQLite; en el hosting va en el volumen |
| `DEMO_MODE` | `true` | Habilita operaciones exclusivas de demo |
| `VERIFY_EGRESS` | `true` | Al arrancar, comprueba una llamada saliente HTTPS |
| `EGRESS_CHECK_URL` | `https://graph.facebook.com/` | Destino de la comprobación, sin token |

## `/api/salud`

Informa versión, Python, SQLite, cuántas veces arrancó el proceso sobre la misma base
(`base.arranques`) y el resultado de la salida HTTPS (`salida_https`). Si `arranques` aumenta tras un
redespliegue, la base sobrevivió. Cualquier código HTTP en `salida_https` prueba que la red sale; un
400 de Meta sin token es lo esperado.

## Puerta de Railway (ADR 0003, D22)

1. Desplegar este repositorio en Railway desde la rama de trabajo; Railway detecta el `Dockerfile`.
2. Montar un volumen en `/data`.
3. Abrir `/api/salud`: `arranques` = 1 y `salida_https.alcanzable` = `true`.
4. Redesplegar y volver a abrir: `arranques` = 2 y el mismo `primer_arranque`.

Si falla cualquiera de los pasos 3 o 4, se pasa al respaldo en Fly.io.
