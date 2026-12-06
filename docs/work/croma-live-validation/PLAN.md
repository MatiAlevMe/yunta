# PLAN — croma-live-validation

**Slug:** `croma-live-validation` · **Actualizado:** 2026-12-06
**Repositorio:** Yunta · **Rama/base:** `fix/croma-live-validation` sobre `origin/develop` (`f1396b2`)

## Objetivo

Validar y corregir la integración real de Croma con el motor de confianza de Yunta: contrato oficial,
conectividad, veinte o más consultas laborales públicas, trazabilidad de fuentes, persistencia de
evidencia, aislamiento por tenant y degradación segura cuando el proveedor falla.

## Alcance

**Dentro:**

- Auditoría del contrato oficial de Croma (`docs.usecroma.com`, OpenAPI y catálogo).
- `app/backend/yunta/engines/croma_adapter.py` y su integración con `optimization/yunta_confianza/`.
- Fuentes documentadas de Ley Chile, Dirección del Trabajo, SUSESO y jurisprudencia laboral del Poder
  Judicial. No se inventan endpoints ni capacidades de identidad.
- Ruta `POST /api/evidence/normative-query` con `source` opcional y compatible hacia atrás.
- Pruebas unitarias del contrato, arnés de 26 consultas live y flujo de persistencia/trust card.
- Informe `VALIDACION_CROMA_LIVE.md` con métricas, fuentes, errores y limitaciones.

**Fuera:**

- Mistral, Pasaporte Inteligente, optimización, frontend, WhatsApp, voz o cualquier otro carril.
- Verificación de identidad, antecedentes penales, habilitación laboral o registros oficiales de personas:
  Croma Chile no ofrece esa capacidad en los endpoints auditados.
- Presentar respuestas de IA como certificación oficial o asesoría legal definitiva.
- Cambios de infraestructura, activación global o publicación sin autorización explícita en el momento.
- Datos personales: solo consultas públicas, generales y sintéticas.

## Contexto que hay que leer

- Reglas: `AGENTS.md`
- Mapa: `docs/README.md`
- Especificación: `docs/work/mvp-cuadrillas/features/09_Confianza_Croma.md`
- Proveedores: `docs/work/mvp-cuadrillas/backend/PROVEEDORES_Y_EXTENSIONES.md`
- Decisión de banderas: `docs/decisions/0007-extensiones-operacionales-por-bandera.md`
- Contrato del motor: `optimization/yunta_confianza/contracts.py` y `providers.py`

## Contexto técnico

| Hecho | Evidencia |
|---|---|
| Croma usa `POST` JSON en `https://api.croma.run` con `Authorization: Bearer` | Documentación oficial de autenticación y quickstart |
| Las respuestas exitosas envuelven el contenido en `data` | Quickstart y referencia OpenAPI |
| Ley Chile expone `norms-search`, `norm` y `articles-search` | Guía oficial de Ley Chile |
| Dirección del Trabajo expone `pronouncements-search` y `pronouncement` | Guía oficial de la DT |
| SUSESO expone `dictamenes-search` y `dictamen` | Guía oficial de SUSESO |
| Poder Judicial expone búsqueda y lectura de sentencias laborales | Guía oficial del Poder Judicial |
| Los endpoints de dataset cuestan 1 crédito y entregan `as_of` | Documentación de datasets y créditos |
| El adaptador previo buscaba `results` en la raíz y perdía URLs y `as_of` | `croma_adapter.py` antes de este slug |
| El motor de confianza persiste `EvidenceRecord` y lo expone en la trust card | `confidence_adapter.py`, migración 005 y `engine.py` |

## Decisiones cerradas

1. El slug y el informe viven en `docs/work/croma-live-validation/`.
2. Las pruebas live usan una clave temporal en `.env` gitignored y/o el backend de Railway autorizado;
   nunca se imprime ni se commitea la clave.
3. Se prueban Ley Chile, DT, SUSESO y jurisprudencia laboral. Solo se conectan al adaptador las fuentes
   que aporten valor y queden verificadas.
4. El adaptador es fail-closed: sin clave, con PII o ante error devuelve un estado explícito y no fabrica
   evidencia.
5. La consulta normativa no reemplaza Yunta Proof, la revisión humana ni la verificación documental.

## Decisiones abiertas

- Si Railway conserva `CROMA_ENABLED=true` después de la validación o vuelve a `false` como estado seguro.
- Si la evidencia normativa live se conserva como cache operativa o solo como evidencia de validación.
- Si se agrega una tabla de cache por consulta normalizada; hoy el adaptador no cachea para no servir
  evidencia vencida sin etiqueta.

## Tareas

### T1 · Auditoría del contrato oficial — hecha
- **Qué:** endpoints, autenticación, parámetros, respuestas, errores, límites y fuentes.
- **Verificación:** documentación oficial y OpenAPI consultados; resumen en el informe.

### T2 · Corrección del adaptador — hecha en código
- **Qué:** desenvolver `data`, mapear campos reales, preservar URL/referencia canónica, `as_of`, alcance,
  `reported_at`, `Idempotency-Key`, reintentos acotados, 402/429/5xx y fuentes DT/SUSESO/PJud.
- **Verificación:** `app/backend/tests/test_croma_contract.py` (15 pruebas) y suite backend completa.

### T3 · Arnés de consultas live — hecha
- **Qué:** 26 casos públicos sobre jornada, temporada, descansos, remuneraciones, obligaciones,
  transporte, seguridad, habilitaciones y fuentes.
- **Verificación:** `scripts/validate_croma_live.py`; **26/26 OK**, 108 referencias, 26/26 citas
  verificadas y salida sanitizada en `evidence/croma_live_results.json`.

### T4 · Persistencia y motor de confianza — hecha
- **Qué:** consulta autorizada → adaptador → API real → `EvidenceRecord` → trust card → aislamiento.
- **Verificación:** `scripts/validate_croma_integration.py`; **9/9 pasos OK**, trust card `SUPPORTED`
  y 0 registros cross-tenant; salida en `evidence/croma_integration_results.json`.

### T5 · Conectividad desde Railway — pendiente de configuración
- **Qué:** confirmar `CROMA_ENABLED` y `CROMA_API_KEY` sin revelar la clave; ejecutar una consulta real
  desde el backend desplegado; distinguir `configured` de `live_tested`.
- **Verificación:** `/api/salud`, `/api/capabilities` y `POST /api/evidence/normative-query`.
- **Estado:** el backend público reporta `croma: deshabilitado`; la consulta live se ejecutó desde el
  backend local con la clave real.

### T6 · Informe y cierre — hecha
- **Qué:** consolidar métricas, fuentes, errores, correcciones, SHA auditado y limitaciones.
- **Verificación:** `VALIDACION_CROMA_LIVE.md` y handoff actualizado.

## Riesgos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| La clave no está disponible en local o Railway sigue con la bandera apagada | No se puede acreditar `live_tested` | Distinguir `configured` de `live_tested`; no simular éxito |
| Croma devuelve textos largos o campos nulos | Mapeo incompleto o citas sin URL | Limitar extractos, conservar `source_reference` canónica y marcar limitaciones |
| Una consulta live devuelve `NO_RESULTS` | Falsa impresión de incumplimiento | Reportar como ausencia de coincidencia, nunca como “cumple” o “no cumple” |
| Costo por créditos | Gasto no previsto | 26 consultas de dataset (1 crédito cada una) y sin bucles de polling |
| Datos personales en jurisprudencia | Fuga al repositorio | Omitir extractos de PJud y sanitizar toda salida |
| Cambios de contrato común | Regresión en otros carriles | Cambios aditivos y compatibles; pruebas completas |

## Registro

La bitácora de lo publicado vive en `CHANGELOG.md`. Este plan no acumula historia.
