# PLAN — acceso-demo

> Máximo ~300 líneas. El estado y la siguiente acción viven en `HANDOFF.md`.

**Slug:** `acceso-demo` · **Actualizado:** `2026-12-06`
**Repositorio:** `yunta` · **Rama/base:** `feat/acceso-demo` desde `develop`

## Objetivo

Reemplazar el acceso por códigos derivados de `DEMO_ACCESS_CODE` por un login de demo con usuarios y
contraseñas reales, persistidos en SQLite, sin convertir la demo en autenticación de producción.

El trabajo conserva el P0 congelado: datos sintéticos, dos faenas, roles contratista/trabajador/revisor y
la misma API de cupos. Solo cambia cómo se autentica una persona y cómo el navegador mantiene la sesión.

## Alcance

**Dentro:**

- ADR 0006 con alternativas, límites y consecuencias.
- Migración `006` con tabla `users` y columnas de sesión (`user_id`, `token_hash`, `revoked_at`,
  `last_seen_at`).
- Hash de contraseña con `hashlib.scrypt` de la biblioteca estándar, sin dependencias nuevas.
- Sesiones persistidas en `sessions`, token opaco y cookie `HttpOnly`, `Secure` configurable,
  `SameSite=Lax`, `Max-Age` configurable (7 días por defecto).
- Endpoints `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`.
- Validación de `Origin` en mutaciones y rechazo de credenciales inválidas.
- Seis usuarios demo: contratista `C01`, trabajadores `W03`, `W01`, `W02` y `W04`, y revisor `R01`.
- Mitigación de fuerza bruta en memoria por IP+usuario, con `429` y `Retry-After` (B-127).
- Seed idempotente para bases existentes y CLI `reset` con credenciales desde entorno o generadas una vez.
- Login web por usuario/contraseña, pestañas según rol y logout.
- Pruebas de login, hash, expiración, revocación, permisos y no filtración de secretos.
- Actualización de guías, OpenAPI, `docs/README.md` y `BACKLOG.md`.

**Fuera:**

- Autenticación de producción, OAuth, MFA, correo, registro público, recuperación de contraseña o
  verificación de identidad.
- Datos personales, RUT, teléfonos, nombres reales o credenciales en Git.
- Cookies de terceros, CORS abierto o sesiones compartidas entre tenants.
- Rate limiting distribuido, auditoría legal o cumplimiento normativo.
- Cambiar la política de cupos, el canal o el alcance del P0.

## Decisiones

1. La credencial permanente vive en `users.password_hash`; la sesión es un token revocable en
   `sessions`, no una contraseña.
2. El navegador usa una cookie `HttpOnly`; no se guardan tokens en `localStorage` ni `sessionStorage`.
3. TTL configurable con `SESSION_TTL_HOURS`, por defecto 168 horas.
4. El recorrido de dos roles usa dos perfiles de navegador (normal e incógnito); una cookie por perfil.
5. `X-Demo-Access` se conserva solo como fallback de tests/CLI y no se muestra en la web.
6. Los passwords demo se leen de `DEMO_PASSWORD_*`; si faltan en local, la CLI genera valores y los
   imprime una vez. Nunca se registran en logs HTTP.

## Tareas y verificación

| Tarea | Criterio | Verificación |
|---|---|---|
| T1 · ADR y slug | Decisión registrada y alcance acotado | `docs/decisions/0006-autenticacion-demo.md` |
| T2 · Migración 006 | `users` y columnas de sesión aplican sobre base existente | `pytest` de migraciones y base temporal |
| T3 · Hash y login | scrypt verifica correctamente y rechaza password inválido | pruebas unitarias de `hash_password`/`verify_password` |
| T4 · Sesión cookie | login crea fila, cookie `HttpOnly`, logout revoca | prueba con `TestClient` y lectura de `Set-Cookie` |
| T5 · Roles | contratista, trabajador y revisor respetan permisos | pruebas 200/401/403 por rol |
| T6 · Seed | crea seis usuarios y no duplica al reiniciar | prueba de seed idempotente y de actualización sobre base con cuatro |
| T7 · Web | login, logout y pestañas por rol | `npm run typecheck && npm run build` |
| T8 · Compatibilidad | `X-Demo-Access` sigue funcionando en tests | suite completa existente |
| T9 · Documentación | guías y handoff describen credenciales y límites | revisión de enlaces y sin secretos |
| T10 · Rate limiting | fallos repetidos devuelven `429` con `Retry-After`; otro usuario no se bloquea | seis pruebas de `tests/test_auth_rate_limit.py` |

## Criterios de cierre

- [x] ADR 0006 aceptado para demo y enlazado desde el índice.
- [x] Migración y seed probados sobre base nueva y base existente.
- [x] Login, logout, expiración y revocación verificados.
- [x] Permisos por rol verificados en API.
- [x] Web compila y muestra login por rol.
- [x] Suite backend completa en verde.
- [x] `X-Demo-Access` sigue disponible como fallback oculto.
- [x] Ningún password, hash o cookie queda en Git ni en logs.
- [x] Guías y handoff actualizados.
- [x] Login limitado por IP+usuario con `429` y prueba de fuerza bruta (B-127).
- [ ] Recorrido en navegador con dos perfiles y despliegue en Railway.

## Riesgos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Confundir sesión con credencial | Se guarda password en el cliente | Solo token opaco en cookie `HttpOnly` |
| Cookie sin CSRF | Mutaciones cross-site | `SameSite=Lax` + validación de `Origin` |
| Credenciales demo en Git o logs | Exposición pública | `DEMO_PASSWORD_*` en entorno; CLI imprime una vez |
| Base existente sin `users` | Nadie puede entrar tras desplegar | `ensure_demo_auth` idempotente al arrancar |
| Dos roles en una cookie | El segundo login pisa al primero | Dos perfiles de navegador documentados |
| Prometer autenticación productiva | Falsa confianza legal | ADR y UI rotulados “demo, no producción” |

## Referencias

- [`ADR 0006`](../../decisions/0006-autenticacion-demo.md)
- [`ADR 0003`](../../decisions/0003-arquitectura-mvp-cuadrillas.md)
- [`HANDOFF.md`](HANDOFF.md)
- [`docs/guides/integracion-backend.md`](../../guides/integracion-backend.md)
- [`docs/guides/demo.md`](../../guides/demo.md)
