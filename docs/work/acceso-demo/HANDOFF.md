# HANDOFF — acceso-demo

> Máximo ~175 líneas. No es bitácora.

**Slug:** `acceso-demo` · **Actualizado:** `2026-12-06` · **Sesión:** rate limiting, seis usuarios y E2E local
**Rama / base:** `feat/acceso-demo` → `develop`; el hardening vive en `demo-hardening` · **Repositorio:** `yunta`

## Objetivo

Entregar un login de demo con usuario y contraseña, roles reales y sesiones persistidas en la base, sin
convertirlo en autenticación de producción ni ampliar el P0 de cupos.

## Estado actual

- **Git:** `feat/acceso-demo` integrada en `develop` y publicada en `origin/develop`. El hardening de
  esta sesión se integró desde la rama local `demo-hardening` sobre el release
  `competitive-release-90` (`58e2f4b`) y se publicó en `origin/develop` el 2026-12-06.
- **Decisión:** ADR 0006 aceptado para la demo; no habilita autenticación productiva.
- **Fix asociado:** `ff5542a` permite cerrar la conexión SQLite en otro hilo del threadpool de FastAPI; el navegador había expuesto `500` intermitentes.
- **Backend:** migración `006`, tabla `users`, sesiones con token opaco, `scrypt`, cookie `HttpOnly`,
  login/logout/me, seed idempotente y validación de `Origin`; suite backend en verde.
- **Rate limiting (B-127):** `yunta/auth/rate_limit.py` cuenta fallos por IP+usuario y por IP en una
  ventana deslizante en memoria. `POST /api/auth/login` responde `429 RATE_LIMITED` con `Retry-After`;
  un login válido limpia el contador de esa identidad. Configurable con `LOGIN_RATE_LIMIT_*` y
  `TRUST_PROXY_HEADERS`.
- **Seis usuarios demo:** además de `contratista`, `trabajador` (W03), `trabajador2` (W01) y `revisor`,
  se agregan `trabajador3` (W02) y `trabajador4` (W04). Así el recorrido de recuperación se puede
  demostrar solo con la UI: 3 confirmados, W04 en espera, cancelación, oferta y aceptación.
- **Web:** botón «Actualizar estado» en la vista del trabajador para ver una oferta nueva sin recargar;
  el canal de la oferta y del evento se lee del servidor en vez de mostrar «canal simulado» fijo.
- **E2E reproducible:** `app/web/scripts/e2e-demo.cjs` y `npm run e2e:demo` ejecutan los 15 pasos con
  Playwright; las credenciales vienen de `DEMO_PASSWORD_*` y los artefactos quedan en
  `app/web/e2e-artifacts/` (ignorado por Git).
- **SPA:** un asset ausente bajo `/assets/*` devuelve `404` en vez del `index.html` con `200`.
- **Web:** login por usuario/contraseña, pestañas por rol, modo solo lectura y logout; typecheck y build
  en verde.
- **Compatibilidad:** `X-Demo-Access` se mantiene como fallback oculto para tests/CLI.
- **Fuera:** registro, recuperación de contraseña, correo, MFA, OAuth, rate limiting distribuido y datos
  personales.

## Decisiones cerradas

- Credencial permanente en `users.password_hash`; sesión revocable en `sessions`.
- Cookie `HttpOnly`, `Secure` configurable, `SameSite=Lax`, TTL `SESSION_TTL_HOURS` (7 días por defecto).
- Cuatro usuarios demo originales: `contratista` (C01), `trabajador` (W03), `trabajador2` (W01) y
  `revisor`; se suman `trabajador3` (W02) y `trabajador4` (W04) para demostrar la recuperación.
- Límite de login en memoria por IP+usuario; no es distribuido ni sobrevive al reinicio. Se acepta para
  la demo y se documenta como mitigación acotada.
- Dos perfiles de navegador para el recorrido contratista/trabajador.
- `X-Demo-Access` no se muestra en la web; solo tests y CLI.
- Passwords desde `DEMO_PASSWORD_*`; fallback CLI genera y muestra una vez.

## Decisiones pendientes

- Ratificar roles y responsables en T0.
- Definir si la demo pública rota las credenciales antes del pitch.
- Confirmar el TTL definitivo para la sesión de demo.
- Cargar `DEMO_PASSWORD_TRABAJADOR3` y `DEMO_PASSWORD_TRABAJADOR4` en Railway y redesplegar.

## Verificación real

| Verificación | Resultado |
|---|---|
| `pytest -q` desde `app/backend` (Python 3.14.6, venv local) | **142 passed** |
| `pytest -q --ignore=tests/test_voice.py` desde la raíz | **207 passed**, 29 subtests passed |
| `pytest -q optimization/tests` (con `PYTHONPATH=optimization`) | **65 passed**, 29 subtests passed |
| `pytest -q` completo desde la raíz | Bloqueado: el venv local no tiene `python-multipart` para `tests/test_voice.py`; no se instaló |
| `npm run typecheck` | Exit 0 |
| `VITE_API_MODE=http npm run build` | Exit 0 |
| `npm run e2e:demo` (Chrome + Playwright, build HTTP + Uvicorn) | **15 pasos OK**: login, 2 faenas, 4 ofertas, 3 confirmaciones, W04 en espera, cancelación, recuperación, aceptación de W04, offline/IndexedDB con recarga, sync única, revisor y `429` de login |
| `docker build --build-arg VITE_API_MODE=http` + contenedor con volumen `/data` | Build OK; `/` y `/api/salud` 200; `/assets/no-existe.js` 404; E2E de 15 pasos OK contra el contenedor |
| E2E tras integrar `competitive-release-90` | **15 pasos OK** contra Uvicorn y contra el contenedor Docker del merge, ambos con 7 migraciones aplicadas |
| Playwright contra Railway (`https://yunta-production.up.railway.app/`) | Login, cookie `HttpOnly`/`Secure`/`SameSite=Lax`, oferta, aceptación, cancelación, reemplazo, offline, revisor y logout: OK (sesión previa, build anterior) |
| Login/logout real con `uvicorn` + `curl` y cookie | 200 login, 200 `/api/auth/me`, 200 dashboard, 401 tras logout |
| Migración `006` sobre base con `001`–`005` + `ensure_demo_auth` | Aplicó solo `006`; creó 4 usuarios sin borrar el tenant |
| Upgrade de usuarios demo | Base con 4 usuarios + `ensure_demo_auth` con 6: conserva faenas/workers y agrega W02/W04 |
| Railway tras push a `develop` | Migración `006` aplicada, bundle nuevo y `auth_demo: OK` después de cargar `DEMO_PASSWORD_*` |
| Smoke del deploy actual | `/` 200 con formulario de login, `/api/salud` y `/api/ready` 200, `/api/auth/me` y `/api/demo/dashboard` 401, reset/voz 404 |
| `X-Demo-Access` en `/api/demo/dashboard` | 200 con fixture; fallback conservado |

**Estado del deploy después del E2E:** Faena A con W03 `CANCELADA`, W01 `ASISTIO` y 1 llegada sincronizada;
Faena B limpia. Es estado sintético, no una demo limpia. Para presentar desde cero hay que reiniciar la base
con la CLI protegida o recrear el volumen de demo.

**No verificado:** rate limiting en el deploy (el build público aún no lo incluye), rotación de
contraseñas, reinicio limpio del deploy y comportamiento en un dispositivo móvil real.

## Problemas conocidos y bloqueos

1. Railway no tiene CLI accesible desde el equipo; el reinicio de la demo debe hacerse desde el panel o
   con una shell/one-off si el plan lo permite.
2. La base del deploy quedó con estado sintético del E2E; hay que reiniciarla antes de una demo limpia.
3. Una cookie por origen impide dos roles en la misma ventana; se usan dos perfiles.
4. La demo pública comparte URL; las credenciales deben rotarse si se filtran.
5. El rate limiting es en memoria y por proceso: no protege entre réplicas ni sobrevive al reinicio. Es
   una mitigación para la demo, no un control productivo.
6. El recorrido en móvil real y la rotación de contraseñas no se han probado.
7. El deploy público sigue con el build anterior: no tiene rate limiting ni los usuarios W02/W04 hasta
   cargar `DEMO_PASSWORD_TRABAJADOR3/4` y redesplegar.

## Siguiente acción

`[manual: usuario]` — Antes de una demo limpia, cargar `DEMO_PASSWORD_TRABAJADOR3` y
`DEMO_PASSWORD_TRABAJADOR4` en Railway, añadir `TRUST_PROXY_HEADERS=true` si se quiere límite por IP
real, redesplegar `develop` con este hardening y reiniciar la base del deploy con
`python -m yunta.demo --db /data/demo.sqlite reset --yes` o recreando el volumen con
`DEMO_SEED_IF_EMPTY=true`. Rotar las contraseñas si la URL se comparte fuera del equipo.

`[agente]` — Con las credenciales y un shell de Railway habilitados, repetir el recorrido de 15 pasos
contra el deploy limpio y confirmar `auth_demo: OK`, seis usuarios y `429` tras cinco fallos.

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md, docs/work/acceso-demo/PLAN.md y HANDOFF.md.
Continúa el login demo: verifica migración 006 sobre una base existente, ejecuta pytest y el build web,
y documenta credenciales y límites sin commitear secretos.
Mantén X-Demo-Access como fallback oculto. No agregues registro, recuperación, MFA, OAuth ni datos
personales. No presentes esta autenticación como producción.
El rate limiting es en memoria por proceso (B-127); no lo presentes como control distribuido.
Los seis usuarios demo solo existen si sus DEMO_PASSWORD_* están definidos en el entorno.
```

## Referencias

- [`PLAN.md`](PLAN.md) · [`ADR 0006`](../../decisions/0006-autenticacion-demo.md)
- [`ADR 0003`](../../decisions/0003-arquitectura-mvp-cuadrillas.md)
- [`docs/guides/integracion-backend.md`](../../guides/integracion-backend.md)
- [`docs/guides/demo.md`](../../guides/demo.md)
