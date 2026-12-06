# HANDOFF — croma-live-validation

**Slug:** `croma-live-validation` · **Actualizado:** 2026-12-06 · **Sesión:** auditoría y corrección del adaptador
**Rama / base:** `fix/croma-live-validation` (local) sobre `origin/develop` `f1396b2` · **Repositorio:** Yunta

## Objetivo

Validar la integración real de Croma con el motor de confianza: contrato oficial, conectividad, consultas
laborales públicas, trazabilidad, persistencia, aislamiento por tenant y degradación segura.

## Estado actual

- **Git:** merge local `--no-ff` de `fix/croma-live-validation` sobre `origin/develop` `1f0ae65`,
  autorizado por el usuario. Push a `origin/develop` en ejecución desde un worktree temporal; el
  worktree principal de otro chat no se tocó.
- **Documentación:** `PLAN.md`, este handoff y el informe `VALIDACION_CROMA_LIVE.md` completos.
- **Código:** adaptador corregido para el sobre `data`, campos reales, URLs, `as_of`, alcance,
  `Idempotency-Key`, reintentos acotados y fuentes DT/SUSESO/PJud. Commits `5c72ac7` (código) y
  `2925f9c` (arneses y evidencia).
- **Verificación live:** **26/26 consultas OK**, **108 referencias**, **26/26 citas verificadas**,
  **0 PII**, **0 citas inventadas**, **0 cross-tenant**, persistencia **9/9** y trust card `SUPPORTED`.
- **Pendiente inmediato:** habilitar `CROMA_ENABLED=true` en Railway, redesplegar el `develop` integrado
  y ejecutar una consulta con la sesión demo temporal; el backend público sigue reportando
  `croma: deshabilitado`.
- **Autorización:** integración en `develop` y push otorgados por el usuario en esta sesión. Cambiar la
  bandera global de Railway sigue siendo una acción manual del usuario.

### Estado por fase

| Fase | Estado | Nota |
|---|---|---|
| T1 Auditoría del contrato oficial | Hecha | Ley Chile, DT, SUSESO, PJud, errores y créditos documentados |
| T2 Corrección del adaptador | Hecha | 15 pruebas de contrato nuevas y suite completa |
| T3 26 consultas live | Hecha | 26/26 OK, 108 referencias, 26/26 citas verificadas |
| T4 Persistencia y trust card | Hecha | Evidencia `LIVE`, lectura, trust card `SUPPORTED`, tenant aislado |
| T5 Conectividad Railway | Bloqueada | El backend público reporta `croma: deshabilitado` |
| T6 Informe y cierre | Hecha | `VALIDACION_CROMA_LIVE.md` con métricas y limitaciones |

### Deudas con fecha

| Deuda | Revisión | Responsable | Criterio de cierre |
|---|---|---|---|
| Prueba live de las 26 consultas | Cerrada | Agente + clave del usuario | `evidence/croma_live_results.json` |
| Flujo de persistencia y trust card | Cerrada | Agente | `evidence/croma_integration_results.json` |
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
- Arnés `scripts/validate_croma_live.py` con 26 casos, filtros documentados (`norm_id`, `type`, `topic`)
  y verificación de una cita por caso contra el endpoint de detalle.
- Arnés `scripts/validate_croma_integration.py` con persistencia, trust card, consulta repetida,
  credencial inválida, núcleo disponible y aislamiento por tenant.
- Corrida live real: 26/26 OK, 108 referencias, 26/26 citas verificadas, 0 PII, 0 citas inventadas,
  latencia p50 513,3 ms y p95 719,7 ms; evidencia sanitizada en `evidence/`.
- Informe `VALIDACION_CROMA_LIVE.md` con capacidades, límites, correcciones, SHA y valor funcional.

**No se tocó:** Mistral, Pasaporte, optimización, frontend, WhatsApp, voz, migraciones ni infraestructura.

## Verificación real

| Verificación | Resultado |
|---|---|
| `pytest -q tests` desde `app/backend` con `PYTHONPATH=""` | **242 passed** |
| `pytest -q tests` desde `optimization` con `PYTHONPATH=""` | **65 passed, 29 subtests** |
| `py_compile` de adaptador y arneses | OK |
| 26 consultas live contra `api.croma.run` | **26/26 OK**; 108 referencias; 5/5 fuentes |
| Verificación de citas live | **26/26** contra `norm`, `pronouncement`, `dictamen` o `ruling` |
| Latencia live p50 / p95 / máx | **513,3 / 719,7 / 2.026,1 ms** |
| Seguridad live | PII bloqueada (RUT, correo, teléfono); prompt injection sin efecto; clave inválida 401 |
| Persistencia y trust card live | **9/9 pasos OK**; `EVIDENCE_NORMATIVE_REFERENCE=SUPPORTED`; 0 cross-tenant |
| Backend público `/api/salud` | 200; `motores.croma: deshabilitado` (último arranque 13:29:28Z) |

**No verificado:** consulta real desde Railway, saldo/costo real de créditos y aplicabilidad legal de
las citas a una faena concreta.

## Problemas conocidos y bloqueos

1. El backend público `https://yunta-production.up.railway.app` responde `/api/salud` con
   `croma: deshabilitado`. La clave local funciona, pero la bandera efectiva del despliegue no está
   activa o el servicio no tomó la variable. Además, Railway sigue `develop`, que no contiene el
   adaptador corregido (`5c72ac7`/`2925f9c`); habilitar solo la bandera devolvería `SCHEMA_ERROR`.
2. La cuenta demo pública exige credenciales que no están en el repositorio; para una consulta desde
   Railway hace falta una sesión temporal autorizada.
3. Ley Chile no devolvió los códigos consolidados: `type=codigo` dio 0 y `norm_id=207436` dio
   `found=false`. Sí funcionan las leyes que modifican el Código y sus artículos con `norm_id`.
4. `articles-search` sin `norm_id` es poco preciso; el arnés usa `norm_id` y filtros.
5. BCN bloquea peticiones automatizadas a su página pública; la verificación se hace por ID canónico y
   endpoint de detalle de Croma.
6. PJud puede contener nombres de partes; el arnés omite carátulas y extractos.

## Siguiente acción

`[manual: usuario]` — en Railway, confirmar `CROMA_ENABLED=true` y la clave, redesplegar el `develop`
integrado y verificar que `/api/salud` muestre `croma: activo`. Entregar el `DEMO_ACCESS_CODE` temporal
para la consulta desde Railway (no una contraseña personal). No pegar la clave de Croma en el chat.

`[agente]` — al confirmar Railway, ejecutar `POST /api/evidence/normative-query` con `norm_id=1191554`
desde el backend desplegado y actualizar la sección Railway del informe; si no hay sesión, dejar la
limitación explícita.

## Criterios de aceptación

- [x] 26 consultas live ejecutadas; 100% de respuestas aceptadas conformes al contrato.
- [x] 100% de referencias aceptadas con procedencia trazable.
- [x] 0 citas inventadas, 0 PII y 0 accesos cross-tenant.
- [x] Persistencia correcta y disponibilidad en la trust card.
- [x] Operación principal disponible con Croma caído.
- [ ] Consulta real desde Railway o evidencia explícita de la limitación.

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md y docs/work/croma-live-validation/HANDOFF.md.
Acción manual: habilitar CROMA_ENABLED=true en Railway, redesplegar y confirmar /api/salud.
Acción de agente: verificar la bandera y, si hay sesión demo temporal, ejecutar una consulta real desde Railway.
Si el prompt y el handoff discrepan, manda el handoff. Confirma la acción manual antes de ejecutar.
```

## Referencias

- Plan: `PLAN.md`
- Informe: `VALIDACION_CROMA_LIVE.md`
- Especificación: `docs/work/mvp-cuadrillas/features/09_Confianza_Croma.md`
- Reglas: `AGENTS.md`
