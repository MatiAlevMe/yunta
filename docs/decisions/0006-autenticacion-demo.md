# ADR 0006 — Autenticación de demo con usuarios y sesiones en SQLite

- **Fecha:** 2026-12-06
- **Estado:** Aceptada para el entorno de demo el 2026-12-06; no habilita autenticación de producción.
- **Decisores:** Sesión de trabajo del 2026-12-06 (decisión del usuario); Product Owner y líder técnico
  por ratificar en T0.
- **Dirección de producto:** [`ADR 0002`](0002-seleccion-coordinacion-cuadrillas.md) y
  [`ADR 0003`](0003-arquitectura-mvp-cuadrillas.md)

## Contexto

La demo usa hoy códigos de acceso derivados de `DEMO_ACCESS_CODE`: `<secreto>-C` para el contratista y
`<secreto>-W01`…`<secreto>-W09` para trabajadores. La tabla `sessions` guarda esos códigos como `id` y la
API los recibe en `X-Demo-Access`. No existe tabla de usuarios ni contraseñas.

El equipo necesita un login reconocible para la demo, con roles distintos y credenciales que se puedan
entregar y rotar. También necesita que la sesión sobreviva al cierre del navegador sin guardar la
contraseña en el cliente. La demo es pública, usa datos sintéticos y no debe confundirse con una
autenticación productiva.

Restricciones:

- P0 congelado: no cambia la política de cupos, el canal ni el alcance del producto.
- Sin dependencias nuevas sin autorización; el backend usa `sqlite3`, FastAPI y la biblioteca estándar.
- Sin datos personales, secretos ni credenciales en Git.
- La base de Railway puede ya tener tenants, faenas y sesiones; no se puede exigir un borrado total para
  desplegar el login.

## Alternativas consideradas

| Alternativa | Ventaja | Problema |
|---|---|---|
| Mantener solo `X-Demo-Access` | Cero código nuevo | No es un login reconocible; los códigos se pierden o no se provisionan |
| Login demo por rol sin usuarios | Muy simple; una pantalla elige rol | No hay credencial por persona ni revocación individual; se parece a un selector de privilegios |
| Usuarios y contraseñas en SQLite (elegida) | Credenciales reales, roles, revocación y sesión persistente | Agrega migración, endpoints, seed y pruebas |
| Proveedor externo (OAuth, Auth0, Clerk) | Identidad madura | Dependencia, cuenta, costo y datos personales; fuera del P0 |
| JWT sin estado en base | Menos escritura | No hay revocación inmediata; el token vive hasta expirar |

## Decisión

### D1 · Credencial y sesión son cosas distintas

- `users.password_hash` guarda un hash `scrypt` con sal por usuario. La contraseña original no se guarda.
- `sessions` guarda un token opaco revocable con `token_hash`, `user_id`, `expires_at`, `revoked_at` y
  `last_seen_at`. El token original solo se entrega al navegador en la cookie.
- El navegador nunca recibe la contraseña ni el hash. Si pierde la cookie, vuelve a iniciar sesión con la
  misma credencial.

### D2 · Cookie `HttpOnly` y sesión en base

- `POST /api/auth/login` valida usuario y contraseña, crea la fila de sesión y responde con
  `Set-Cookie: yunta_session=<token>; HttpOnly; Secure; SameSite=Lax; Max-Age=...; Path=/`.
- `HttpOnly` evita que JavaScript lea el token. `Secure` se controla con `SESSION_COOKIE_SECURE` y debe
  estar activo en Railway. `SameSite=Lax` evita el envío en POST cross-site.
- Las mutaciones validan `Origin` contra el host de la solicitud. No se usa `localStorage` ni
  `sessionStorage` para tokens.
- `SESSION_TTL_HOURS` define la duración; por defecto 168 horas (7 días). `expires_at` en la base y
  `Max-Age` de la cookie deben coincidir.
- `POST /api/auth/logout` marca `revoked_at` y borra la cookie.

### D3 · Roles y datos demo

| Usuario | Rol | Actor | Uso recomendado |
|---|---|---|---|
| `contratista` | `CONTRACTOR` | `C01` | Panel, faenas, convocatoria, cancelación y recuperación |
| `trabajador` | `WORKER` | `W03` (PODA) | Aceptar, rechazar, cancelar y lista de espera en Faena A |
| `trabajador2` | `WORKER` | `W01` (PODA) | Reemplazo y recuperación en Faena A |
| `trabajador3` | `WORKER` | `W02` (PODA) | Segunda confirmación para completar cupos de Faena A |
| `trabajador4` | `WORKER` | `W04` (PODA) | Lista de espera y reemplazo tras una cancelación |
| `revisor` | `REVIEWER` | `R01` | Lectura del panel y auditoría; sin mutaciones |

Los usuarios se siembran sobre los fixtures existentes. No se agregan nombres reales, RUT, teléfonos ni
documentos. El revisor es solo lectura. `trabajador3` y `trabajador4` se agregaron para que el recorrido
de recuperación (cancelar una confirmación y ofrecer el cupo a la lista de espera) pueda demostrarse
solo con la UI, sin códigos ocultos.

### D4 · Recorrido con dos roles

Una cookie por origen se comparte entre pestañas. Para que contratista y trabajador actúen casi al mismo
tiempo se usan **dos perfiles de navegador**: ventana normal para contratista e incógnito para
trabajador. Cada perfil tiene su propia cookie y su propia sesión en la base. No se implementa
suplantación ni un selector que cambie de rol dentro de la misma sesión.

### D5 · Compatibilidad con `X-Demo-Access`

- El login web deja de mostrar el panel de códigos.
- `get_session` acepta `Authorization: Bearer` y, como fallback oculto, `X-Demo-Access` cuando
  `DEMO_MODE=true`.
- El fallback se conserva para la CLI, los tests existentes y la operación de emergencia. No se documenta
  como el flujo principal ni se expone en la UI.

### D6 · Provisionamiento

- Passwords en `DEMO_PASSWORD_CONTRATISTA`, `DEMO_PASSWORD_TRABAJADOR`, `DEMO_PASSWORD_TRABAJADOR2`,
  `DEMO_PASSWORD_TRABAJADOR3`, `DEMO_PASSWORD_TRABAJADOR4` y `DEMO_PASSWORD_REVISOR`. Nunca se
  commitean.
- `ensure_demo_auth` corre al arrancar y crea o actualiza los usuarios demo sin borrar tenants, faenas ni
  asignaciones. Esto permite desplegar sobre una base existente.
- `yunta.demo reset` en local puede generar passwords aleatorios para los roles sin variable y mostrarlos
  una vez por consola. El arranque HTTP nunca imprime credenciales.
- Si faltan las variables en un despliegue, el login queda sin usuarios y la API sigue cerrada salvo por
  el fallback de tests/CLI. No se inventa una contraseña por defecto.

## Consecuencias

- Se agrega la migración `006` y la tabla `users`; `sessions` gana columnas nullable para no romper filas
  existentes.
- Se agregan tres endpoints y se actualiza OpenAPI con el esquema `CookieSession` además de `DemoAccess`.
- El frontend cambia el panel de códigos por un formulario de usuario/contraseña y muestra pestañas según
  rol.
- El build web y la suite backend deben verificar el flujo; no se declara integrado hasta ejecutarlos.
- La demo no es autenticación productiva: no hay registro, recuperación, MFA, verificación de identidad,
  rate limiting distribuido ni auditoría legal. Esos puntos requieren otro ADR. El login sí tiene una
  mitigación en memoria por IP/usuario (B-127) con respuesta `429`; no es un control distribuido.
- Si la URL y las credenciales se publican, deben rotarse. La rotación se hace por variable de entorno y
  redespliegue; las sesiones existentes siguen válidas hasta expirar o revocarse.

## Referencias

- OWASP, *Session Management Cheat Sheet*: preferir cookies `HttpOnly; Secure; SameSite` y no guardar
  tokens en `localStorage`/`sessionStorage`.
- [`ADR 0003`](0003-arquitectura-mvp-cuadrillas.md), D10 (SQLite), D16 (acceso demo) y D22 (Railway).
- [`PLAN.md` del slug archivado](../archive/acceso-demo/PLAN.md) y [`HANDOFF.md`](../archive/acceso-demo/HANDOFF.md).
