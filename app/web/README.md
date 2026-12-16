# Yunta Web — web V4 (`app/web/`)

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

Recorre la web V4 con Chrome y Playwright contra el backend real (31 pasos): convocatoria, aceptación con
transporte, rechazo, cancelación, recuperación, nómina CSV, llegada offline sincronizada, Proof bilateral,
evaluaciones de ambos lados, pasaporte (habilidad, horario, perfil, preferencias, cambios, enlaces y vista
pública revocada), chat web y del contratista, nueva faena, planificación optimizada, What-if, datos
faltantes, normativa, cumplimiento, resultados y revisión autorizada. Los pasos que dependen de IA, Croma o
banderas apagadas exigen el estado de error real (503/403), no un éxito simulado. Requiere una base demo
recién reiniciada y la UI en el mismo origen que `/api`:

```bash
# 1. Reiniciar la base con passwords sintéticos definidos en el entorno
PYTHONPATH=app/backend python -m yunta.demo --db data/demo.sqlite reset --yes

# 2a. Build servida por uvicorn (desde la raíz)
VITE_API_MODE=http npm --prefix app/web run build
PYTHONPATH=app/backend WEB_DIST=app/web/dist python -m uvicorn yunta.main:app --port 8791
# 2b. o servidor de desarrollo con proxy: VITE_API_MODE=http npm run dev  →  BASE_URL=http://localhost:5173

# 3. Ejecutar el recorrido (otra terminal)
cd app/web
DEMO_PASSWORD_CONTRATISTA=... DEMO_PASSWORD_TRABAJADOR=... DEMO_PASSWORD_TRABAJADOR2=... DEMO_PASSWORD_TRABAJADOR3=... DEMO_PASSWORD_TRABAJADOR4=... DEMO_PASSWORD_REVISOR=... BASE_URL=http://127.0.0.1:8791 npm run e2e:demo
```

En PowerShell, definir `$env:PYTHONPATH='app/backend'`, `$env:VITE_API_MODE='http'` y
`$env:WEB_DIST='app/web/dist'` antes del comando correspondiente.

`E2E_OUT` cambia la carpeta de reporte y capturas (por defecto `app/web/e2e-artifacts/`, ignorada por Git),
`PLAYWRIGHT_CHANNEL` el navegador (Chrome instalado por defecto) y `ONLY` limita los pasos por prefijo. El
proxy de Vite conserva `Host` porque la guarda same-origin del backend compara `Origin` con `Host`; usa
`localhost` (no `127.0.0.1`) con el servidor de desarrollo.

## Estructura

Diseño de producto V4 («Yunta, simple por diseño»), con navegación por rol:

- `src/ui/` — design system: tokens en `index.css` (Bosque, Verde acción, Marfil, Tinta, Ámbar, Rojo
  suave; Lato con respaldo de sistema; objetivos ≥44 px) y primitivas (`primitives.tsx`) más estados
  reutilizables (`states.tsx`: cargando, vacío, permiso, IA no disponible, conflicto, sin conexión).
- `src/app/` — sesión y lecturas remotas (`session.tsx`), router mínimo con History API (`router.tsx`),
  formato es-CL / America/Santiago (`format.ts`) y shells por rol (`shells.tsx`).
- `src/screens/contractor/` — inicio, faenas (detalle, convocatoria, seguimiento, recuperación, nómina,
  condiciones), personas y búsqueda con IA, planificación (asignación, What-if, datos faltantes), mensajes,
  confianza (evidencia, jornadas, cumplimiento, normativa), terreno offline y resultados.
- `src/screens/worker/` — inicio, ofertas (aceptar, cupo, sin cupo, rechazar/cancelar), oportunidades,
  chat web y pasaporte (perfil, preferencias, competencias y respaldo, horarios, historial, confirmación
  bilateral, evaluación, enlaces, cambios, entrevista con IA) y pasaporte público `/passport/s/:token`.
- `src/screens/reviewer/` y `src/screens/shared/` — revisión autorizada de respaldo, login, soporte,
  chat y evaluación compartidos.

`src/views/` y `src/components/` son la interfaz anterior; ya no se usan y quedan pendientes de retiro.
