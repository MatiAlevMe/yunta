# HANDOFF — frontend-mvp

> Máximo ~175 líneas. No es bitácora.

**Slug:** `frontend-mvp` · **Actualizado:** `2026-12-06` · **Sesión:** apertura del slug y planificación
**Rama / base:** `feat/frontend-mvp` desde `develop` (`d02b4b5`) · **Repositorio:** Yunta

## Objetivo

Construir el prototipo/frontend P0 en `app/web/` (React + Vite + TypeScript + Tailwind + `lucide-react`) con vistas de contratista, trabajador, captura local de llegada (`/terreno`) y zona futura separada, operando con fixtures sintéticos tipados alineados al contrato backend sin calcular verdad operacional ni usar estado optimista.

## Estado actual

- **Git:** `develop` sincronizado con `origin/develop` (`d02b4b5`); creada rama `feat/frontend-mvp`.
- **Documentación:** `PLAN.md` y `HANDOFF.md` iniciales redactados; pendiente indexación en `docs/README.md`.
- **Implementación:** `app/web/` aún no creado; listo para scaffold autorizado.
- **Pendiente inmediato:** crear scaffold `app/web/`, instalar dependencias, implementar vistas y verificar build.
- **Pendiente de autorización:** push a `develop` o `main`, despliegue público o cambios fuera de `app/web/` y `docs/work/frontend-mvp/`.

### Estado por fase

| Fase | Estado | Nota |
|---|---|---|
| Apertura y plan | En curso | `PLAN.md` y `HANDOFF.md` creados |
| Scaffold e implementación | Pendiente | Autorización concedida por Gabriel |
| Verificación y push rama | Pendiente | `npm run typecheck`, `npm run build` y `git push -u origin feat/frontend-mvp` |

## Completado en esta sesión

- Sincronizado `develop` con `origin/develop` (`d02b4b5`) y creada rama `feat/frontend-mvp`.
- Leídos `AGENTS.md`, ADR 0002/0003/0004, `2026-12-05-mvp-cuadrillas.md`, `mvp-cuadrillas/{PLAN,ROLES,HANDOFF}.md`, `INTEGRACION_BACKEND.md`, `features/{01,06,11,16}` y `app/backend/yunta/main.py`.
- Redactados `docs/work/frontend-mvp/PLAN.md` y `HANDOFF.md` iniciales.

**No se tocó:** `app/backend/`, `voice/`, `Dockerfile`, `docs/plans/`, `docs/decisions/`, `docs/work/mvp-cuadrillas/` ni `main`.

## Verificación real

| Verificación | Resultado |
|---|---|
| `node -v` / `npm -v` | `v24.19.0` / `11.17.0` |
| `git merge --ff-only origin/develop` | Actualizado `552faf4..d02b4b5` |

**No verificado:** build de `app/web/`, pruebas de UI ni integración con backend real.

## Problemas conocidos y bloqueos

1. `app/backend/yunta/main.py` solo expone `GET /api/salud`; los endpoints de dominio aún no existen, por lo que `app/web/` operará inicialmente con `MockYuntaApiClient`.

## Siguiente acción

`[manual: usuario]` — Ninguna por ahora (autorización de scaffold y `npm install` ya concedida).

`[agente]` — Implementar scaffold en `app/web/`, ejecutar `npm install`, `npm run typecheck`, `npm run build`, actualizar este handoff y publicar `feat/frontend-mvp`.

## Criterios de aceptación pendientes

- [ ] `app/web/` creado con React + Vite + TS + Tailwind + `lucide-react` y compilando sin errores.
- [ ] Vistas Contratista, Trabajador, Terreno Offline y Zona Futura implementadas sin estado optimista.
- [ ] `npm run typecheck` y `npm run build` exitosos y registrados aquí.
- [ ] Fila de `frontend-mvp` agregada a `docs/README.md` en commit separado.
- [ ] Rama `feat/frontend-mvp` publicada en `origin`.

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md y el handoff del slug correspondiente (`frontend-mvp`).
Acción manual: ninguna.
Acción de agente: completar scaffold en app/web/, verificar build, actualizar HANDOFF.md y publicar feat/frontend-mvp.
Si el prompt y el handoff discrepan, manda el handoff. Confirma la acción manual antes de ejecutar.
```

## Referencias

- Plan: `PLAN.md`
- Contexto: `docs/PROJECT_CONTEXT.md`
- Roadmap: `docs/ROADMAP.md`
- Reglas: `AGENTS.md`
- Decisiones: `docs/decisions/0002-seleccion-coordinacion-cuadrillas.md`, `docs/decisions/0003-arquitectura-mvp-cuadrillas.md`, `docs/decisions/0004-alcance-ampliado-por-etapas.md`
- Contrato backend candidato: `docs/work/mvp-cuadrillas/backend/INTEGRACION_BACKEND.md`
