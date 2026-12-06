# HANDOFF — acceso-demo

> Máximo ~175 líneas. No es bitácora.

**Slug:** `acceso-demo` · **Actualizado:** `2026-12-06` · **Sesión:** login demo con usuarios y sesiones en SQLite
**Rama / base:** `feat/acceso-demo` → `develop` · **Repositorio:** `yunta`

## Objetivo

Entregar un login de demo con usuario y contraseña, roles reales y sesiones persistidas en la base, sin
convertirlo en autenticación de producción ni ampliar el P0 de cupos.

## Estado actual

- **Git:** `feat/acceso-demo` integrada en `develop` y publicada en `origin/develop`; la rama de trabajo no se publicó.
- **Decisión:** ADR 0006 aceptado para la demo; no habilita autenticación productiva.
- **Fix asociado:** `ff5542a` permite cerrar la conexión SQLite en otro hilo del threadpool de FastAPI; el navegador había expuesto `500` intermitentes.
- **Backend:** migración `006`, tabla `users`, sesiones con token opaco, `scrypt`, cookie `HttpOnly`,
  login/logout/me, seed idempotente y validación de `Origin`; suite backend en verde.
- **Web:** login por usuario/contraseña, pestañas por rol, modo solo lectura y logout; typecheck y build
  en verde.
- **Compatibilidad:** `X-Demo-Access` se mantiene como fallback oculto para tests/CLI.
- **Fuera:** registro, recuperación, correo, MFA, OAuth y datos personales.

## Decisiones cerradas

- Credencial permanente en `users.password_hash`; sesión revocable en `sessions`.
- Cookie `HttpOnly`, `Secure` configurable, `SameSite=Lax`, TTL `SESSION_TTL_HOURS` (7 días por defecto).
- Cuatro usuarios demo: `contratista` (C01), `trabajador` (W03), `trabajador2` (W01) y `revisor`.
- Dos perfiles de navegador para el recorrido contratista/trabajador.
- `X-Demo-Access` no se muestra en la web; solo tests y CLI.
- Passwords desde `DEMO_PASSWORD_*`; fallback CLI genera y muestra una vez.

## Decisiones pendientes

- Ratificar roles y responsables en T0.
- Definir si la demo pública rota las credenciales antes del pitch.
- Decidir si se agrega rate limiting antes de exponer la URL.
- Confirmar el TTL definitivo para la sesión de demo.

## Verificación real

| Verificación | Resultado |
|---|---|
| `pytest -q` desde `app/backend` (Python 3.14.5, venv local) | **121 passed** |
| `pytest -q --ignore=tests/test_voice.py` desde la raíz | **173 passed**, 29 subtests passed |
| `pytest -q` completo desde la raíz | Bloqueado: el venv local no tiene `python-multipart` para `tests/test_voice.py`; no se instaló |
| `npm run typecheck` | Exit 0 |
| `VITE_API_MODE=http npm run build` | Exit 0 |
| Playwright local con Chrome y build servida por el backend | Login, 4 roles, oferta, aceptación, cancelación, reemplazo W01, offline con IndexedDB y revisor: OK |
| Playwright contra Railway (`https://yunta-production.up.railway.app/`) | Login, cookie `HttpOnly`/`Secure`/`SameSite=Lax`, oferta, aceptación, cancelación, reemplazo, offline, revisor y logout: OK |
| Login/logout real con `uvicorn` + `curl` y cookie | 200 login, 200 `/api/auth/me`, 200 dashboard, 401 tras logout |
| Migración `006` sobre base con `001`–`005` + `ensure_demo_auth` | Aplicó solo `006`; creó 4 usuarios sin borrar el tenant |
| Railway tras push a `develop` | Migración `006` aplicada, bundle nuevo y `auth_demo: OK` después de cargar `DEMO_PASSWORD_*` |
| `X-Demo-Access` en `/api/demo/dashboard` | 200 con fixture; fallback conservado |

**Estado del deploy después del E2E:** Faena A con W03 `CANCELADA`, W01 `ASISTIO` y 1 llegada sincronizada;
Faena B limpia. Es estado sintético, no una demo limpia. Para presentar desde cero hay que reiniciar la base
con la CLI protegida o recrear el volumen de demo.

**No verificado:** rate limiting, rotación de contraseñas, reinicio limpio del deploy y comportamiento en
un dispositivo móvil real.

## Problemas conocidos y bloqueos

1. Railway no tiene CLI accesible desde el equipo; el reinicio de la demo debe hacerse desde el panel o
   con una shell/one-off si el plan lo permite.
2. La base del deploy quedó con estado sintético del E2E; hay que reiniciarla antes de una demo limpia.
3. Una cookie por origen impide dos roles en la misma ventana; se usan dos perfiles.
4. La demo pública comparte URL; las credenciales deben rotarse si se filtran.
5. No hay rate limiting; se acepta para demo y queda como deuda B-127.
6. El recorrido en móvil real y la rotación de contraseñas no se han probado.

## Siguiente acción

`[manual: usuario]` — Antes de una demo limpia, reiniciar la base del deploy con
`python -m yunta.demo --db /data/demo.sqlite reset --yes` desde una shell/one-off de Railway, o recrear el
volumen de demo con `DEMO_SEED_IF_EMPTY=true` y `DEMO_PASSWORD_*` cargados. Rotar las contraseñas si la URL
se comparte fuera del equipo.

`[agente]` — Si se habilita una shell de Railway, ejecutar el reset y confirmar `auth_demo: OK`, cero
asignaciones y los cuatro usuarios; después repetir el Playwright contra el deploy limpio.

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md, docs/work/acceso-demo/PLAN.md y HANDOFF.md.
Continúa el login demo: verifica migración 006 sobre una base existente, ejecuta pytest y el build web,
y documenta credenciales y límites sin commitear secretos.
Mantén X-Demo-Access como fallback oculto. No agregues registro, recuperación, MFA, OAuth ni datos
personales. No presentes esta autenticación como producción.
```

## Referencias

- [`PLAN.md`](PLAN.md) · [`ADR 0006`](../../decisions/0006-autenticacion-demo.md)
- [`ADR 0003`](../../decisions/0003-arquitectura-mvp-cuadrillas.md)
- [`docs/guides/integracion-backend.md`](../../guides/integracion-backend.md)
- [`docs/guides/demo.md`](../../guides/demo.md)
