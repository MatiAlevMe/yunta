# Yunta Web — Prototipo P0 (`app/web/`)

Frontend del MVP de coordinación de cupos y recuperación de cuadrillas agrícolas (`ADR 0003 D9`).

> **Estado actual:** Opera por defecto en modo **mock local con datos sintéticos**
> (`MockYuntaApiClient`). En `VITE_API_MODE=http` usa el read model y las mutaciones
> `/api/demo/*` con la cookie de sesión y `/api/arrivals/sync` para la cola offline. El `Dockerfile`
> compila `app/web` y sirve la UI en el mismo origen que `/api`; la imagen compila por defecto
> `VITE_API_MODE=http` (mock con `--build-arg VITE_API_MODE=mock`). El recorrido E2E por la UI está
> automatizado en `scripts/e2e-demo.cjs` y verificado contra la build HTTP local.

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
- `VITE_API_MODE=http`: usa `HttpYuntaApiClient` contra `/api/demo/*` para lecturas y mutaciones, y `/api/arrivals/sync` para la cola offline. La UI inicia sesión con los usuarios demo de ADR 0006 y la cookie `HttpOnly` guarda la sesión. **Verificado por API y Playwright:** lecturas, aceptar/rechazar/cancelar, recuperación, llegadas idempotentes y recorrido completo en navegador.

## E2E por la UI (`npm run e2e:demo`)

Automatiza el recorrido P0 con Chrome y Playwright: login, dos faenas, cuatro ofertas, tres confirmaciones, lista de espera, cancelación, recuperación, aceptación del reemplazo, offline con IndexedDB, revisor y `429` del login. Requiere una base demo recién reiniciada y un servidor con la build HTTP:

```bash
# 1. Reiniciar la base con passwords sintéticos definidos en el entorno
python -m yunta.demo --db data/demo.sqlite reset --yes

# 2. Servir la UI + API en un origen (desde la raíz)
VITE_API_MODE=http npm --prefix app/web run build
WEB_DIST=app/web/dist python -m uvicorn yunta.main:app --port 8791

# 3. Ejecutar el recorrido (otra terminal)
cd app/web
DEMO_PASSWORD_CONTRATISTA=... DEMO_PASSWORD_TRABAJADOR=... \
DEMO_PASSWORD_TRABAJADOR2=... DEMO_PASSWORD_TRABAJADOR3=... \
DEMO_PASSWORD_TRABAJADOR4=... DEMO_PASSWORD_REVISOR=... \
BASE_URL=http://127.0.0.1:8791 npm run e2e:demo
```

`E2E_OUT` cambia la carpeta de reporte y capturas (por defecto `app/web/e2e-artifacts/`, ignorada por Git). `PLAYWRIGHT_CHANNEL` cambia el navegador; por defecto usa Chrome instalado. El script no commitea credenciales ni artefactos y exige `DEMO_PASSWORD_*` en el entorno.

## Vistas incluidas

El Pasaporte Laboral estÃ¡ integrado en la sesiÃ³n del trabajador (`WorkerPassportView`) y se consulta desde
`ContractorView` mediante el endpoint autorizado. Incluye perfil, competencias, disponibilidad, historial,
confianza, Proof y enlaces compartidos; la vista de contratista omite datos confidenciales.

1. **Contratista:** panel operacional de faenas A/B, convocatoria de trabajadores sintéticos con oferta explícita, cupos publicados/confirmados/disponibles, lista de espera FIFO, ofertas con estado de entrega separado de confirmación, cancelación con motivo obligatorio, recuperación de vacantes e historial de eventos.
2. **Trabajador:** selector de trabajador sintético (`W01`–`W09`), condiciones declaradas, aceptar/rechazar/cancelar en 2 pasos, comprobante operacional y aviso inequívoco `NO VIAJES` sin cupo confirmado.
3. **Terreno (Offline):** captura local de llegadas en IndexedDB en modo avión simulado/real con sincronización explícita idempotente y resolución visible de conflictos (`CONFLICT`).
4. **Zona Futura:** boletas, liquidaciones, facturas, trámites y verificación/Croma aislados bajo el rótulo `Futuro / no implementado / sin validez`, sin montos, RUT, sellos ni documentos aparentes.
