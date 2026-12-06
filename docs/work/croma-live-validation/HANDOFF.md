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
- **Railway:** verificado. Se cargaron `CROMA_ENABLED=true`, `CROMA_API_KEY` y `CROMA_BASE_URL`, se
  desplegó `develop` y `/api/salud` reporta `croma: activo`. Una consulta real devolvió `200 OK` con 5
  referencias; evidencia en `evidence/croma_railway_probe.json`.
- **Autorización:** integración en `develop`, push y activación de la bandera de Railway otorgados por el
  usuario en esta sesión.

### Estado por fase

| Fase | Estado | Nota |
|---|---|---|
| T1 Auditoría del contrato oficial | Hecha | Ley Chile, DT, SUSESO, PJud, errores y créditos documentados |
| T2 Corrección del adaptador | Hecha | 15 pruebas de contrato nuevas y suite completa |
| T3 26 consultas live | Hecha | 26/26 OK, 108 referencias, 26/26 citas verificadas |
| T4 Persistencia y trust card | Hecha | Evidencia `LIVE`, lectura, trust card `SUPPORTED`, tenant aislado |
| T5 Conectividad Railway | Hecha | `/api/salud` activo; consulta real 200 `OK`, 5 referencias |
| T6 Informe y cierre | Hecha | `VALIDACION_CROMA_LIVE.md` con métricas y limitaciones |

### Deudas con fecha

| Deuda | Revisión | Responsable | Criterio de cierre |
|---|---|---|---|
| Prueba live de las 26 consultas | Cerrada | Agente + clave del usuario | `evidence/croma_live_results.json` |
| Flujo de persistencia y trust card | Cerrada | Agente | `evidence/croma_integration_results.json` |
| Confirmar Railway | Cerrada | Agente + usuario | `/api/salud` con `croma: activo`; consulta real 200 `OK` |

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
| `pytest -q tests` desde `app/backend` con `PYTHONPATH=""` | **269 passed** en `develop` final (`23d4954`); 242 en la rama |
| `pytest -q tests` desde `optimization` con `PYTHONPATH=""` | **65 passed, 29 subtests** |
| `py_compile` de adaptador y arneses | OK |
| 26 consultas live contra `api.croma.run` | **26/26 OK**; 108 referencias; 5/5 fuentes |
| Verificación de citas live | **26/26** contra `norm`, `pronouncement`, `dictamen` o `ruling` |
| Latencia live p50 / p95 / máx | **513,3 / 719,7 / 2.026,1 ms** |
| Seguridad live | PII bloqueada (RUT, correo, teléfono); prompt injection sin efecto; clave inválida 401 |
| Persistencia y trust card live | **9/9 pasos OK**; `EVIDENCE_NORMATIVE_REFERENCE=SUPPORTED`; 0 cross-tenant |
| Backend público `/api/salud` | 200; `croma: activo`; deployment `3893e24c` (`SUCCESS`) |
| Consulta real desde Railway | **200 `OK`**, 5 referencias, sesión `CONTRACTOR` |

**No verificado:** saldo/costo real de créditos y aplicabilidad legal de las citas a una faena concreta.

## Problemas conocidos y bloqueos

1. Las variables `CROMA_ENABLED`, `CROMA_API_KEY` y `CROMA_BASE_URL` no estaban cargadas en el servicio
   `yunta` de Railway. Se cargaron y verificaron; si el servicio se recrea o cambia de entorno, hay que
   repetir la carga.
2. La consulta desde Railway usó el `DEMO_ACCESS_CODE` existente, sin imprimirlo ni guardarlo en Git.
3. Ley Chile no devolvió los códigos consolidados: `type=codigo` dio 0 y `norm_id=207436` dio
   `found=false`. Sí funcionan las leyes que modifican el Código y sus artículos con `norm_id`.
4. `articles-search` sin `norm_id` es poco preciso; el arnés usa `norm_id` y filtros.
5. BCN bloquea peticiones automatizadas a su página pública; la verificación se hace por ID canónico y
   endpoint de detalle de Croma.
6. PJud puede contener nombres de partes; el arnés omite carátulas y extractos.

## Siguiente acción

`[manual: usuario]` — ninguna. Las variables de Railway ya están cargadas y el servicio desplegado.

`[agente]` — decidir en una sesión posterior si el slug se archiva; el trabajo y la evidencia están
cerrados.

## Criterios de aceptación

- [x] 26 consultas live ejecutadas; 100% de respuestas aceptadas conformes al contrato.
- [x] 100% de referencias aceptadas con procedencia trazable.
- [x] 0 citas inventadas, 0 PII y 0 accesos cross-tenant.
- [x] Persistencia correcta y disponibilidad en la trust card.
- [x] Operación principal disponible con Croma caído.
- [x] Consulta real desde Railway (200 `OK`, 5 referencias).

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md y docs/work/croma-live-validation/HANDOFF.md.
Acción manual: ninguna; Railway ya está verificado.
Acción de agente: revisar el estado final y decidir si el slug se archiva.
Si el prompt y el handoff discrepan, manda el handoff. Confirma la acción manual antes de ejecutar.
```

## Referencias

- Plan: `PLAN.md`
- Informe: `VALIDACION_CROMA_LIVE.md`
- Especificación: `docs/work/mvp-cuadrillas/features/09_Confianza_Croma.md`
- Reglas: `AGENTS.md`
