# app/backend — backend del MVP

Python 3.14 + FastAPI + SQLite (`sqlite3` estándar), según el ADR 0003. Datos sintéticos de demo.
Hoy solo expone `GET /api/salud`, usado en la puerta de hosting de Railway (D22).

## Ejecutar en local (Windows, desde `app/backend`)

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest -q tests
.venv\Scripts\python -m uvicorn yunta.main:app --port 8000
```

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
