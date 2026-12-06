# HANDOFF — croma-live-validation

**Slug:** `croma-live-validation` · **Actualizado:** 2026-12-06 · **Sesión:** auditoría y corrección del adaptador
**Rama / base:** `fix/croma-live-validation` (local) sobre `origin/develop` `f1396b2` · **Repositorio:** Yunta

## Objetivo

Validar la integración real de Croma con el motor de confianza: contrato oficial, conectividad, consultas
laborales públicas, trazabilidad, persistencia, aislamiento por tenant y degradación segura.

## Estado actual

- **Git:** `develop` se actualizó por fast-forward a `origin/develop` `f1396b2` sin conflictos. La rama
  `fix/croma-live-validation` vive en un worktree separado y no se publicó.
- **Documentación:** `PLAN.md`, este handoff y el informe `VALIDACION_CROMA_LIVE.md` (en curso).
- **Código:** adaptador corregido para el sobre `data`, campos reales, URLs, `as_of`, alcance,
  `Idempotency-Key`, reintentos acotados y fuentes DT/SUSESO/PJud.
- **Verificación:** 242 pruebas backend y 65 de optimización aprobadas en esta sesión.
- **Pendiente inmediato:** ejecutar las pruebas live con `CROMA_API_KEY` y confirmar Railway.
- **Pendiente de autorización:** integrar en `develop`, publicar o cambiar la bandera global de Railway.

### Estado por fase

| Fase | Estado | Nota |
|---|---|---|
| T1 Auditoría del contrato oficial | Hecha | Ley Chile, DT, SUSESO, PJud, errores y créditos documentados |
| T2 Corrección del adaptador | Hecha en código | 15 pruebas de contrato nuevas |
| T3 26 consultas live | Pendiente | Arnés listo; falta clave real |
| T4 Persistencia y trust card | Pendiente | Arnés listo; falta clave real |
| T5 Conectividad Railway | Bloqueada | El backend público reporta `croma: deshabilitado` |
| T6 Informe y cierre | En curso | Métricas live pendientes |

### Deudas con fecha

| Deuda | Revisión | Responsable | Criterio de cierre |
|---|---|---|---|
| Prueba live de las 26 consultas | Antes de cerrar el slug | Quien tenga la clave | JSON sanitizado con tasa de respuestas válidas y errores reales |
| Flujo de persistencia y trust card | Antes de cerrar el slug | Agente | `EvidenceRecord` LIVE recuperado y claim `SUPPORTED` |
| Confirmar Railway | Antes de cerrar el slug | Usuario | `/api/salud` con `croma: activo` y una consulta real aceptada |

## Completado en esta sesión

- Auditoría de la documentación oficial de Croma y contraste con el adaptador.
- Corrección del defecto crítico del sobre `data`: el adaptador anterior devolvía `SCHEMA_ERROR` con
  respuestas válidas.
- Mapeo de Ley Chile `articles-search`, `norms-search`, DT, SUSESO y PJud con referencia canónica,
  URL cuando existe, `as_of`, alcance y limitaciones.
- Bloqueo local de PII, validación de jurisdicción y fuente, `Idempotency-Key`, reintentos acotados y
  manejo explícito de 401/402/403/429/5xx, JSON inválido y respuestas sin texto citable.
- Cambios aditivos en el motor de confianza: `source_reference`, `scope` y `version` preservados.
- Arnés `scripts/validate_croma_live.py` con 26 casos y métricas; arnés
  `scripts/validate_croma_integration.py` para persistencia, trust card y tenant.

**No se tocó:** Mistral, Pasaporte, optimización, frontend, WhatsApp, voz, migraciones ni infraestructura.

## Verificación real

| Verificación | Resultado |
|---|---|
| `pytest -q tests` desde `app/backend` con `PYTHONPATH=""` | **242 passed** |
| `pytest -q tests` desde `optimization` con `PYTHONPATH=""` | **65 passed, 29 subtests** |
| `py_compile` de adaptador y arneses | OK |
| Consultas live contra `api.croma.run` | **No ejecutadas**: falta `CROMA_API_KEY` local |
| Backend público `/api/salud` | 200; `motores.croma: deshabilitado` |
| Persistencia y trust card live | **No ejecutados** |

**No verificado:** tasa de éxito live, latencia real, exactitud normativa, citas live, costo real,
conectividad desde Railway y persistencia con respuesta live.

## Problemas conocidos y bloqueos

1. No existe `.env` local ni `CROMA_API_KEY` en el entorno del agente; `railway` CLI no está instalado.
2. El backend público `https://yunta-production.up.railway.app` responde `/api/salud` con
   `croma: deshabilitado`. Las credenciales pueden estar cargadas, pero la bandera efectiva no está activa
   o el despliegue no las tomó.
3. La cuenta demo pública exige credenciales que no están en el repositorio.
4. BCN bloquea peticiones automatizadas a su página pública; la verificación de URLs se hace por el
   identificador canónico de Croma y no por `curl` a BCN.
5. PJud puede contener nombres de partes; el arnés omite esos extractos.

## Siguiente acción

`[manual: usuario]` — crear `/Users/arakito/.local/share/opencode/worktree/croma-live-validation/fix-croma-live-validation/.env`
con `CROMA_ENABLED=true`, `CROMA_API_KEY=<clave>` y `CROMA_BASE_URL=https://api.croma.run`. En Railway,
confirmar `CROMA_ENABLED=true` y redesplegar `develop` (o la rama) para que `/api/salud` muestre
`croma: activo`. No pegar la clave en el chat.

`[agente]` — al detectar `.env`, ejecutar los dos arneses, completar `VALIDACION_CROMA_LIVE.md` y repetir
las pruebas si hay correcciones.

## Criterios de aceptación pendientes

- [ ] 26 consultas live ejecutadas; 100% de respuestas aceptadas conformes al contrato.
- [ ] 100% de referencias aceptadas con procedencia trazable.
- [ ] 0 citas inventadas, 0 PII y 0 accesos cross-tenant.
- [ ] Persistencia correcta y disponibilidad en la trust card.
- [ ] Operación principal disponible con Croma caído.
- [ ] Consulta real desde Railway o evidencia explícita de la limitación.

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md y docs/work/croma-live-validation/HANDOFF.md.
Acción manual: crear el .env del worktree con CROMA_ENABLED=true y CROMA_API_KEY; confirmar Railway.
Acción de agente: ejecutar scripts/validate_croma_live.py y scripts/validate_croma_integration.py y completar el informe.
Si el prompt y el handoff discrepan, manda el handoff. Confirma la acción manual antes de ejecutar.
```

## Referencias

- Plan: `PLAN.md`
- Informe: `VALIDACION_CROMA_LIVE.md`
- Especificación: `docs/work/mvp-cuadrillas/features/09_Confianza_Croma.md`
- Reglas: `AGENTS.md`
