# Yunta Web — Prototipo P0 (`app/web/`)

Frontend del MVP de coordinación de cupos y recuperación de cuadrillas agrícolas (`ADR 0003 D9`).

> **Estado actual:** Opera en modo **mock local con datos sintéticos** (`MockYuntaApiClient`). El backend actual en `app/backend/yunta/main.py` solo expone `GET /api/salud`; todavía no está conectado a endpoints reales de dominio.

## Requisitos

- Node.js `v24.x` (verificado con `v24.19.0`)
- npm `11.x` (verificado con `11.17.0`)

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
- `VITE_API_MODE=http`: usa `HttpYuntaApiClient` sobre el mismo origen (`/api/*` con proxy en desarrollo hacia `http://127.0.0.1:8000`) usando las rutas canónicas de `INTEGRACION_BACKEND.md` (`GET /api/dashboard`, `GET /api/faenas`, `GET /api/workers/me/assignments`, `POST /api/assignments/{id}/accept|decline|cancel|waitlist`, `POST /api/faenas/{id}/recover`, `POST /api/arrivals/sync`).

## Vistas incluidas

1. **Contratista:** panel operacional de faenas A/B, cupos publicados/confirmados/disponibles, lista de espera FIFO, ofertas con estado de entrega separado de confirmación, cancelación con motivo obligatorio, recuperación de vacantes e historial de eventos.
2. **Trabajador:** selector de trabajador sintético (`W01`–`W09`), condiciones declaradas, aceptar/rechazar/cancelar en 2 pasos, comprobante operacional y aviso inequívoco `NO VIAJES` sin cupo confirmado.
3. **Terreno (Offline):** captura local de llegadas en IndexedDB en modo avión simulado/real con sincronización explícita idempotente y resolución visible de conflictos (`CONFLICT`).
4. **Zona Futura:** boletas, liquidaciones, facturas, trámites y verificación/Croma aislados bajo el rótulo `Futuro / no implementado / sin validez`, sin montos, RUT, sellos ni documentos aparentes.
