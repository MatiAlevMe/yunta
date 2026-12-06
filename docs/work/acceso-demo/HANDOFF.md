# HANDOFF — acceso-demo

> Máximo ~175 líneas. No es bitácora.

**Slug:** `acceso-demo` · **Actualizado:** `2026-12-06` · **Sesión:** login demo con usuarios y sesiones en SQLite
**Rama / base:** `feat/acceso-demo` → `develop` · **Repositorio:** `yunta`

## Objetivo

Entregar un login de demo con usuario y contraseña, roles reales y sesiones persistidas en la base, sin
convertirlo en autenticación de producción ni ampliar el P0 de cupos.

## Estado actual

- **Git:** `feat/acceso-demo` integrada en `develop` y publicada en `origin/develop` (`b488073`); la rama de trabajo no se publicó.
- **Decisión:** ADR 0006 aceptado para la demo; no habilita autenticación productiva.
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
| `pytest -q` desde `app/backend` (Python 3.14.5, venv local) | **120 passed** |
| `pytest -q --ignore=tests/test_voice.py` desde la raíz | **172 passed**, 29 subtests passed |
| `pytest -q` completo desde la raíz | Bloqueado: el venv local no tiene `python-multipart` para `tests/test_voice.py`; no se instaló |
| `npm run typecheck` | Exit 0 |
| `VITE_API_MODE=http npm run build` | Exit 0 |
| Login/logout real con `uvicorn` + `curl` y cookie | 200 login, 200 `/api/auth/me`, 200 dashboard, 401 tras logout |
| Migración `006` sobre base con `001`–`005` + `ensure_demo_auth` | Aplicó solo `006`; creó 4 usuarios sin borrar el tenant |
| Railway tras push a `develop` | Migración `006` aplicada y bundle nuevo servido; `auth_demo: SIN_CREDENCIALES` hasta cargar `DEMO_PASSWORD_*` |
| `X-Demo-Access` en `/api/demo/dashboard` | 200 con fixture; fallback conservado |

**No verificado:** recorrido en navegador con dos perfiles, carga de variables en Railway, rotación de
passwords, rate limiting y comportamiento detrás del proxy de Railway.

## Problemas conocidos y bloqueos

1. Railway no tiene CLI accesible desde el equipo; las variables se cargan en el panel web.
2. La base existente recibe los usuarios con `ensure_demo_auth` al arrancar; falta confirmarlo en Railway.
3. Una cookie por origen impide dos roles en la misma ventana; se usan dos perfiles.
4. La demo pública comparte URL; las credenciales deben rotarse si se filtran.
5. No hay rate limiting; se acepta para demo y queda como deuda B-127.
6. El recorrido de dos perfiles y la rotación de passwords no se han probado en el navegador.

## Siguiente acción

`[manual: usuario]` — Cargar las credenciales demo entregadas fuera de Git en
`DEMO_PASSWORD_CONTRATISTA`, `DEMO_PASSWORD_TRABAJADOR`, `DEMO_PASSWORD_TRABAJADOR2` y
`DEMO_PASSWORD_REVISOR`; además `SESSION_TTL_HOURS=168` y `SESSION_COOKIE_SECURE=true`; redesplegar.

`[agente]` — Tras el redespliegue, verificar `auth_demo: OK` en `/api/salud`, login/logout en navegador
con dos perfiles, cookie `Secure` en HTTPS y que el recorrido contratista/trabajador conserva el estado.
Registrar el resultado y no commitear credenciales.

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
