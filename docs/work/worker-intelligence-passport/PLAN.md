# PLAN — worker-intelligence-passport

**Slug:** `worker-intelligence-passport` · **Actualizado:** 2026-12-06  
**Repositorio:** Yunta · **Rama/base:** `feat/pasaporte-yunta` / `develop`

## Objetivo

Dejar un Pasaporte Laboral Yunta enchufable al backend: perfil estructurado, competencias,
disponibilidad, historial probado, confianza bilateral y agentes LLM con salida estructurada,
confirmación humana y trazabilidad. El resultado verificable es una suite backend completa en verde,
migración reproducible y UI de consulta/edición sin secretos ni integraciones externas ficticias.

## Alcance

**Dentro:**

- Cliente Mistral configurable, JSON Schema/Pydantic, timeout/reintentos, coste y trazas.
- Smart Profile, Smart Filter y Smart Enrichment sin fallback silencioso; propuestas no mutantes.
- Pasaporte, catálogo de competencias, disponibilidad, historial de asignaciones/Proof/evaluaciones,
  versionado, shares de lectura, apelación y corrección.
- Endpoints FastAPI, migración SQL, adaptación de snapshot/optimización y vista web.
- Fixtures sintéticos y pruebas de integración, seguridad, determinismo y migración.

**Fuera:**

- Publicar secretos, datos personales, WhatsApp/ElevenLabs/Croma reales sin credenciales y contrato.
- Mutaciones automáticas por LLM, reservas/ofertas o cambio de autoridad del backend.
- Push, despliegue y cambio de rama sin autorización.

## Contexto técnico

| Hecho | Evidencia |
|---|---|
| Backend FastAPI y SQLite con migraciones | `app/backend/yunta/main.py`, `persistence/migrations/` |
| F03/F05/F07/F09/F10/F13 existentes | `app/backend/yunta/agents/`, `engines/`, `services/` |
| Configuración por entorno | `app/backend/yunta/config.py`, `.env.example` |
| Rama ya creada por trabajo previo | `git branch --show-current` = `feat/pasaporte-yunta` |

## Decisiones cerradas

1. Mistral es proveedor configurable; sin API key el sistema falla cerrado con `LLM_UNAVAILABLE` y
   ofrece edición manual.
2. Toda propuesta LLM se valida contra modelos Pydantic y requiere confirmación humana para mutar.
3. El backend conserva autoridad sobre perfil, Proof, evaluaciones y asignaciones.
4. Los datos de tests y demos son IDs sintéticos (`W01`, etc.).

## Decisiones abiertas

- Proveedor/modelo y límites de coste definitivos para producción.
- Política de retención y acceso a `llm_traces` y shares.
- Contrato final de Croma y conectores de mensajería/voz.
- Revisión humana de la migración y del contrato frontend antes de desplegar.

## Tareas

### T1 · Auditar y conservar el trabajo existente

- **Qué:** revisar diff, rama y archivos generados por Antigravity sin resetear.
- **Criterio:** no se pierde trabajo previo y cada cambio queda identificado.
- **Verificación:** `git status`, `git diff --check`, revisión de imports.

### T2 · Cliente LLM seguro

- **Qué:** cliente Mistral, plantillas versionadas, schema estricto, sanitización, timeout/reintentos,
  trazas y errores explícitos.
- **Criterio:** respuesta válida tipada o error observable; nunca fallback keyword silencioso.
- **Verificación:** fixture LLM y pruebas de agentes.

### T3 · Pasaporte y persistencia

- **Qué:** migración 008, servicio de pasaporte, competencias, disponibilidad, historial y shares.
- **Criterio:** CRUD autorizado, versionado e idempotencia sin datos personales.
- **Verificación:** suite backend y prueba de migraciones.

### T4 · Agentes y seguridad

- **Qué:** conectar Smart Profile/Filter/Enrichment y reforzar identidad, confirmación y dirección de
  evaluaciones.
- **Criterio:** actor no puede confirmar ni apelar en nombre de otro; propuestas no mutan.
- **Verificación:** integración completa y casos negativos.

### T5 · Integración de motores y frontend

- **Qué:** snapshot con disponibilidad explícita, historial/confianza en diagnóstico y vista de
  pasaporte consumiendo contratos existentes.
- **Criterio:** el motor usa evidencia persistida y la UI no inventa estados.
- **Verificación:** endpoint E2E y compile del backend.

### T6 · Cierre reproducible

- **Qué:** documentar verificación real, límites y siguiente acción; commits atómicos.
- **Criterio:** tests reproducibles y handoff actualizado.
- **Verificación:** `uv run --no-project --with-requirements app/backend/requirements-dev.txt pytest app/backend/tests -q`.

## Riesgos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| API key/modelo Mistral ausente | Agentes no operan en vivo | Fail-closed, fixture local y edición manual |
| Cambios no commiteados previos | Conflicto o pérdida | No resetear; revisar y commitear por unidad |
| Datos históricos incompletos | Confianza parcial | Indicadores con cobertura/limitaciones explícitas |
| Contrato Croma aún no cerrado | Verificación externa pendiente | Adaptador aislado y sin afirmar integración real |

## Archivos bajo este slug

Backend `app/backend/yunta/{agents,llm_client.py,api/passport_routes.py,services/passport.py,engines/evaluation_service.py,persistence/migrations/008_labor_passport.sql}` y cambios de integración asociados; pruebas y componentes `app/web/src/{components/passport,views/WorkerPassportView.tsx}`; `.env.example`; este PLAN/HANDOFF.

No tocar `main`, secretos, `docs/archive/`, ni publicar/pushear sin autorización.
