# Yunta Web — Prototipo P0 (`app/web/`)

Frontend del MVP de coordinación de cupos y recuperación de cuadrillas agrícolas (`ADR 0003 D9`).

> **Estado actual:** Opera por defecto en modo **mock local con datos sintéticos**
> (`MockYuntaApiClient`). En `VITE_API_MODE=http` usa el read model y las mutaciones
> `/api/demo/*` con `X-Demo-Access`, y `/api/arrivals/sync` para la cola offline. El `Dockerfile`
> compila `app/web` y sirve la UI en el mismo origen que `/api`; la imagen compila por defecto
> `VITE_API_MODE=http` (mock con `--build-arg VITE_API_MODE=mock`). El despliegue de esa UI en
> Railway y el recorrido interactivo quedan en `BACKLOG.md` B-125/B-126.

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
- `VITE_API_MODE=http`: usa `HttpYuntaApiClient` contra `/api/demo/*` para lecturas y mutaciones, y `/api/arrivals/sync` para la cola offline. La UI pide dos códigos derivados de `DEMO_ACCESS_CODE` (D16): contratista (`<secreto>-C`) para leer y trabajador (`<secreto>-W01`…) para acciones. **Verificado por API:** lecturas, aceptar/rechazar/cancelar, recuperación y llegadas idempotentes. **Pendiente:** recorrido real en navegador con IndexedDB y despliegue conectado.

## Vistas incluidas

1. **Contratista:** panel operacional de faenas A/B, convocatoria de trabajadores sintéticos con oferta explícita, cupos publicados/confirmados/disponibles, lista de espera FIFO, ofertas con estado de entrega separado de confirmación, cancelación con motivo obligatorio, recuperación de vacantes e historial de eventos.
2. **Trabajador:** selector de trabajador sintético (`W01`–`W09`), condiciones declaradas, aceptar/rechazar/cancelar en 2 pasos, comprobante operacional y aviso inequívoco `NO VIAJES` sin cupo confirmado.
3. **Terreno (Offline):** captura local de llegadas en IndexedDB en modo avión simulado/real con sincronización explícita idempotente y resolución visible de conflictos (`CONFLICT`).
4. **Zona Futura:** boletas, liquidaciones, facturas, trámites y verificación/Croma aislados bajo el rótulo `Futuro / no implementado / sin validez`, sin montos, RUT, sellos ni documentos aparentes.
