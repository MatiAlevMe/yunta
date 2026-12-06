# PLAN — release-ui-qa

**Slug:** `release-ui-qa` · **Rama local:** `feat/release-ui-qa` · **Base:** `origin/develop` (`7df9aca`)
**Responsable de rol:** Agente 4 (Frontend, UX/UI, Offline, Infraestructura y QA independiente)

## 1. Problema y objetivo

Cerrar la integración funcional extremo a extremo de Yunta en `app/web/`, el dashboard operacional, el
cliente offline con aislamiento estricto (`B-134`), la verificación de infraestructura (`B-135`, `B-136`) y
un gate independiente de QA que audite todos los flujos reales sin mocks productivos ni métricas
hardcodeadas.

## 2. Alcance y límites de propiedad

- **Propiedad exclusiva de este carril:** `app/web/` (vistas, cliente HTTP, adaptador offline IndexedDB,
  service worker, scripts Playwright), pruebas de QA independiente y documentación/handoff del slug.
- **No se modifican unilateralmente** servicios backend de los Agentes 1, 2 y 3 (`app/backend/yunta/`). Todo
  defecto o brecha backend detectada se registra explícitamente con propietario, evidencia y reproducción.
- **Restricciones UX/producto:** sin chat, conversación ni audio en la web; sin mocks productivos, métricas
  inventadas ni pantallas decorativas; sin merge ni push sin autorización explícita; sin operaciones remotas
  destructivas ni reinicios de bases existentes.

## 3. Entregables verificables

1. **Frontend funcional conectado a API real (`app/web/`):**
   - Autenticación (`POST /api/auth/login`, `/logout`, `/me`) y creación real de trabajadores por contratista
     (`POST /api/workers`); brecha de autorregistro documentada para Agente 1 (`DEF-01`).
   - Gestión de faenas: creación + publicación (`POST /api/faenas`, `/publish`), edición real
     (`PATCH /api/faenas/{id}`), convocatorias individuales y por lote FIFO, y plan Smart Recovery
     (`GET /api/faenas/{id}/recovery-plan` + `POST /api/demo/faenas/{id}/recover`).
   - Inteligencia operacional: F05, costo de oportunidad, despacho gobernado, F08/F14 What-If + economía, y
     Smart Enrichment adaptado al contrato de Agente 2 (`day_start_time`/`day_end_time` explícitos y manejo
     de `503 PROVIDER_UNAVAILABLE`).
   - Pasaporte Laboral: edición de perfil, competencias (`POST`/`PATCH`/`DELETE`), disponibilidad, historial
     de revisiones (`GET /api/passport/me/revisions`), oportunidades compatibles (`GET /api/passport/me/opportunities`),
     continuidad (`GET /api/workers/me/continuity`) y compartición con 8 secciones, TTL configurable y ruta
     SPA pública `/passport/s/{token}` sin sesión (`GET /api/passport/shared/{token}`).
   - Confianza, Yunta Proof y Evaluaciones bilaterales: catálogo dinámico de preguntas
     (`GET /api/agents/evaluations/questions`), formulario completo de evaluación para ambos roles +
     rectificar/retirar/apelar, código operacional y QR SVG escaneable sin dependencias externas, y separación
     estricta de acciones por rol (`CONTRACTOR_ACK` vs `WORKER_ACK`).
   - Exportación CSV (`GET /api/faenas/{id}/roster.csv`) con confirmación de alcance F12.
2. **Dashboard operacional (F11):**
   - Indicadores conectados a respuestas reales del backend: cobertura confirmada, cobertura potencial (F05),
     cobertura realizada / jornadas verificadas bilateralmente / pendientes / disputadas (F13 Proof), vacantes,
     recuperaciones y tiempo real de recuperación, cancelaciones, disponibilidad, restricciones de transporte,
     alertas documentales/operacionales, resumen What-If y sección separada de simulación F15.
3. **Offline endurecido (`B-134`, F16):**
   - IndexedDB v2 aislado por `(tenant_id, user_id/actor_id, demo_run_id)` para cola de `CHECKIN` y
     `CHECKOUT` + caché de lectura de asignaciones del trabajador y contratista.
   - Persistencia tras recarga sin red (`sw.js`), orden `CHECKIN` → `CHECKOUT`, recuperación de `SENDING`
     interrumpidos, reintentos acotados, conflictos sin sobrescritura, pausa limpia ante expiración `401`
     sin perder cola y logout seguro con aviso de pendientes y purga del espacio de usuario.
   - Prueba Playwright real con `set_offline(True)`, recarga sin red y reconexión.
4. **Infraestructura (`B-135`, `B-136`):**
   - Auditoría de `Dockerfile`, `DATABASE_PATH`, `/data`, migraciones incrementales, `/api/salud`,
     `/api/ready`, arranque/reinicio local con SQLite persistente y configuración segura de banderas y
     usuarios demo. Sin redespliegues ni operaciones remotas no autorizadas.
5. **Gate QA independiente + Matriz de trazabilidad:**
   - E2E HTTP del flujo completo, concurrencia, permisos/RBAC, seguridad (CSRF, rate-limit, CSV injection),
     reinicio/persistencia, `npm run typecheck`, build `VITE_API_MODE=http`, Playwright ambos roles +
     offline real `B-134` + enlace compartido `/passport/s/{token}`, y regresión completa de `pytest`.

## 4. Riesgos y dependencias

- Endpoints backend faltantes (autorregistro `POST /api/auth/register`, proyección unificada en `/api/dashboard`,
  código OTP Proof verificado en servidor) se registran como defectos/dependencias para Agentes 1 y 3 sin
  inventar mocks.
- Docker Desktop detenido en el host local impide correr `docker build` localmente; se reportará con exactitud.
