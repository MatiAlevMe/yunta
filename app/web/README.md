# Yunta Web — Prototipo P0 (`app/web/`)

Frontend del MVP de coordinación de cupos y recuperación de cuadrillas agrícolas (`ADR 0003 D9`).

> **Estado actual:** Opera por defecto en modo **mock local con datos sintéticos**
> (`MockYuntaApiClient`). El Core expone rutas de dominio, pero el DTO que consume este frontend y
> varias rutas de escritura todavía no están reconciliados; el E2E HTTP es el trabajo del slug
> `demo-e2e`. El `Dockerfile` ya compila `app/web` y sirve la UI en el mismo origen que `/api`.

## Requisitos

- Node.js `22.x` o superior (verificado con `v22.23.2`; el build de Docker usa `node:22-slim`)
- npm `10.x` o superior (verificado con `10.9.8`)

## Comandos

```bash
cd app/web
npm install
npm run dev        # Servidor local en http://localhost:5173
npm run typecheck  # Verificación estricta de TypeScript
npm run build      # Compila bundle estático en app/web/dist/
npm run preview    # Previsualiza el bundle compilado
```

## Modos de API (`VITE_API_MODE`)

- Por defecto (`mock`): usa `MockYuntaApiClient` con fixtures sintéticos (`W01`–`W09`, Faena A y Faena B), latencia asíncrona simulada y sin confirmaciones optimistas.
- `VITE_API_MODE=http`: usa `HttpYuntaApiClient` sobre el mismo origen (`/api/*` con proxy en desarrollo hacia `http://127.0.0.1:8000`). **No verificado todavía:** el cliente no envía `X-Demo-Access`, el DTO del Core no coincide con `DashboardSnapshot`/`FaenaDetail` y faltan rutas como `/api/workers/me/assignments`, `/api/arrivals/sync`, `/api/faenas/{id}/recover` y la cancelación por contratista. La brecha y su plan viven en `docs/work/demo-e2e/PLAN.md`.

## Vistas incluidas

1. **Contratista:** panel operacional de faenas A/B, cupos publicados/confirmados/disponibles, lista de espera FIFO, ofertas con estado de entrega separado de confirmación, cancelación con motivo obligatorio, recuperación de vacantes e historial de eventos.
2. **Trabajador:** selector de trabajador sintético (`W01`–`W09`), condiciones declaradas, aceptar/rechazar/cancelar en 2 pasos, comprobante operacional y aviso inequívoco `NO VIAJES` sin cupo confirmado.
3. **Terreno (Offline):** captura local de llegadas en IndexedDB en modo avión simulado/real con sincronización explícita idempotente y resolución visible de conflictos (`CONFLICT`).
4. **Zona Futura:** boletas, liquidaciones, facturas, trámites y verificación/Croma aislados bajo el rótulo `Futuro / no implementado / sin validez`, sin montos, RUT, sellos ni documentos aparentes.
