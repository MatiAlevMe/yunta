# PLAN — verificacion-core

> Máximo ~300 líneas. El estado y la siguiente acción viven en `HANDOFF.md`.

**Slug:** `verificacion-core` · **Actualizado:** `2026-12-06`
**Repositorio:** `yunta` · **Rama/base:** `fix/verificacion-core` desde `develop`

## Objetivo

Contrastar el código del núcleo con la documentación que lo describe y corregir las discrepancias: que
ninguna afirmación escrita en `ROADMAP.md`, en los handoffs o en las guías contradiga lo que el
repositorio hace, y que la suite y el entorno de pruebas se puedan reproducir desde cero.

El P0 sigue congelado. Este slug no amplía alcance: verifica, corrige y documenta.

## Alcance

**Dentro:**

- Auditoría cruzada código ↔ documentación en cuatro frentes: dominio de cupos, API y seguridad,
  configuración, migraciones y despliegue, y contrato frontend ↔ backend.
- Corrección de la documentación de estado desactualizada: `ROADMAP.md`, `HANDOFF.md` de
  `mvp-cuadrillas`, índice de `docs/README.md` y el backlog cuando corresponda.
- Corrección de defectos de código encontrados por la auditoría, siempre que no cambien el contrato de
  cupos, el P0 ni las decisiones de los ADR 0002/0003/0006/0007.
- Reproducción de la suite completa en un entorno limpio y registro de la diferencia con lo que dicen los
  handoffs.
- Comprobación de conexión de ElevenLabs acotada a verificar credencial, modelo `scribe_v2` de STT y
  modelo `eleven_v3` de TTS. La voz permanece apagada en la demo.

**Fuera:**

- Prueba de canal real de WhatsApp/Meta y sus credenciales: la resuelve otro responsable.
- Rediseño de la interfaz y del guion de demo: los resuelve otro responsable.
- Activar `VOICE_ENABLED`, `OPTIMIZED_WAVES_ENABLED`, `WHAT_IF_APPLY_ENABLED`, `LLM_ENABLED`,
  `BACKGROUND_JOBS_ENABLED` o `CROMA_ENABLED` en la demo sin autorización explícita.
- Cambiar reglas de negocio, estados, la política `FIFO_COMPATIBLE` o el esquema de la base.
- Push a `develop` o `main`, borrar ramas remotas, publicar o cambiar visibilidad.
- Agregar dependencias de ejecución al contenedor.

## Contexto técnico

Hechos comprobados el 2026-12-06 contra el repositorio y el despliegue, no contra la documentación.

| Hecho | Evidencia |
|---|---|
| `develop` limpio en `48f05e6`, sincronizado con `origin/develop` | `git status`, `git log` |
| `/`, `/api/salud`, `/api/ready` responden 200 en el despliegue público | `curl` a `yunta-production.up.railway.app` |
| El despliegue corre 7 migraciones y `auth_demo: OK` | `/api/salud` |
| El canal del despliegue está en `simulated` y la voz en `configured_not_probed` | `/api/salud` → `capacidades` |
| `pytest app/backend/tests optimization/tests`: 223 passed, 29 subtests | ejecución local, Python 3.14.6, rama con `develop` integrado |
| `tests/test_voice.py` no colecciona con `app/backend/.venv`: falta `python-multipart` | ejecución local, error de colección |
| El código de canal, voz y adaptadores de motores ya existe | `app/backend/yunta/integrations/`, `engines/` |
| `docs/ROADMAP.md` afirma que faltan persistencia, offline, pruebas E2E e integración de motores | `docs/ROADMAP.md`, Fase 2 |
| El `HANDOFF.md` de `mvp-cuadrillas` nombra una rama inexistente y da `/api/ready` por ausente | `docs/work/mvp-cuadrillas/HANDOFF.md` |

## Decisiones cerradas

1. La verificación no amplía el P0: si un hallazgo exige cambiar alcance, se registra como deuda o ADR.
2. Los hallazgos se clasifican por severidad: **A** contradice un ADR o una afirmación verificada;
   **B** documento o contrato desactualizado; **C** detalle menor.
3. Ninguna corrección de código toca estados, transacciones ni política de cupos sin una prueba que
   demuestre la discrepancia.
4. La documentación *evergreen* no describe progreso: si un documento afirma estado, se retira la
   afirmación en lugar de actualizarla.
5. La voz se verifica contra el proveedor sin quedar activa en la demo (ADR 0003, D23).
6. Los datos de la auditoría y de las pruebas son sintéticos; no se incorporan teléfonos, audios,
   credenciales ni bases de datos a Git.

## Decisiones abiertas

- Autorización para activar temporalmente `VOICE_ENABLED` y `VERIFY_VOICE_PROVIDER` en el servicio de
  Railway y así verificar la credencial real. Sin autorización, la voz queda «configurada, no probada».
- Si un hallazgo de severidad A requiere un ADR nuevo, su alcance y fecha.

## Tareas

### T1 · Arranque del slug

- **Qué:** abrir el trabajo con rama local, plan y handoff propios.
- **Cómo:** rama `fix/verificacion-core` desde `develop`; este plan; `HANDOFF.md`; alta en
  `docs/README.md`.
- **Criterio de aceptación:** el slug está indexado y declara alcance, rama y responsable de rol.
- **Verificación:** `docs/README.md` lista el slug; `git branch --show-current` coincide con el plan.

### T2 · Auditoría cruzada código ↔ documentación

- **Qué:** comparar dominio, API, configuración y frontend con lo que afirman los ADR, el plan del MVP,
  las guías y los handoffs.
- **Cómo:** cuatro revisiones de solo lectura en paralelo; cada inconsistencia se registra con
  `archivo:línea` en ambos lados y severidad A/B/C.
- **Criterio de aceptación:** existe un informe con hallazgos, severidad y evidencia, y una sección de lo
  verificado como consistente.
- **Verificación:** informe en `AUDITORIA.md` del slug, sin secretos ni datos personales.

### T3 · Entorno y suite reproducibles

- **Qué:** que cualquier integrante ejecute la suite completa sin adivinar dependencias.
- **Cómo:** documentar el entorno real (intérprete, entorno virtual, dependencias) y fijar el comando
  único de prueba; si falta una dependencia de pruebas, declararla en el archivo de desarrollo que
  corresponda.
- **Criterio de aceptación:** el comando documentado corre desde un clon limpio y cubre backend,
  optimización y voz, con las pruebas *live* excluidas por defecto.
- **Verificación:** ejecución registrada con versión de Python y conteo de pruebas.

### T4 · Corrección de la documentación de estado

- **Qué:** retirar de `ROADMAP.md` las afirmaciones de progreso y corregir lo que los handoffs dan por
  pendiente o por inexistente.
- **Cómo:** el roadmap conserva fases y criterios; el progreso vive en los handoffs. Se corrigen rama,
  rutas y capacidades del `HANDOFF.md` de `mvp-cuadrillas`.
- **Criterio de aceptación:** ningún documento *evergreen* describe progreso; ningún handoff afirma algo
  que el código o el despliegue contradicen.
- **Verificación:** revisión cruzada de todos los enlaces y afirmaciones tocadas.

### T5 · Corrección de defectos de código

- **Qué:** resolver los hallazgos de severidad A que sean defectos, no decisiones de producto.
- **Cómo:** una corrección por commit, con prueba que falle antes y pase después.
- **Criterio de aceptación:** la suite completa sigue en verde y no cambia el contrato de cupos.
- **Verificación:** prueba nueva o ajustada más suite completa.

### T6 · Verificación de ElevenLabs

- **Qué:** comprobar que la credencial y los modelos declarados funcionan.
- **Cómo:** STT con audio sintético corto y TTS con texto breve, usando `VOICE_ENABLED` y
  `VERIFY_VOICE_PROVIDER`; sin guardar audio ni transcripción en Git.
- **Criterio de aceptación:** el resultado queda registrado como verificado o como fallo con causa; la
  voz no se presenta como función de la demo.
- **Verificación:** salida de la prueba en vivo sin credenciales, y actualización de B-124.

### T7 · Cierre y traspaso

- **Qué:** dejar el trabajo verificable y con dueño.
- **Cómo:** handoff con estado real, verificación, bloqueos y siguiente acción; backlog actualizado.
- **Criterio de aceptación:** una persona externa entiende qué se verificó, qué no y qué falta.
- **Verificación:** revisión del handoff contra la evidencia registrada.

## Matriz de afirmación y evidencia

| Afirmación permitida | Evidencia obligatoria | Tarea |
|---|---|---|
| «El código del núcleo coincide con la documentación» | Informe de auditoría con hallazgos corregidos o justificados | T2, T5 |
| «La suite completa se reproduce» | Comando, versión de Python y conteo desde un clon limpio | T3 |
| «El despliegue público está operativo» | Respuestas 200 de `/`, `/api/salud` y `/api/ready` | T2 |
| «ElevenLabs responde» | Prueba en vivo con credencial, sin secretos en Git | T6 |
| «El canal real funciona» | **No se afirma**: lo resuelve otro responsable | — |

## Riesgos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Corregir documentación hacia lo que el documento dice y no hacia el código | Se propaga una ficción | Cada corrección cita el código o la ejecución que la respalda |
| Tocar el dominio para «arreglar» un hallazgo | Se rompe el P0 verificado | Sin cambios de contrato; prueba primero, código después |
| Duplicar trabajo con los slugs de canal e interfaz | Conflictos de rama | Este slug no toca `integrations/` ni `app/web/` salvo defecto acotado y coordinado |
| Activar banderas para probar | Cambia el comportamiento de la demo pública | Autorización explícita y reversión inmediata |
| Filtrar credenciales en la evidencia | Exposición pública | Solo estado y códigos HTTP; nunca valores ni teléfonos |

## Referencias

- Reglas y mapa: [`AGENTS.md`](../../../AGENTS.md), [`docs/README.md`](../../README.md), [`docs/work/README.md`](../README.md)
- Fases: [`docs/ROADMAP.md`](../../ROADMAP.md)
- Decisiones: [`ADR 0002`](../../decisions/0002-seleccion-coordinacion-cuadrillas.md),
  [`ADR 0003`](../../decisions/0003-arquitectura-mvp-cuadrillas.md),
  [`ADR 0004`](../../decisions/0004-alcance-ampliado-por-etapas.md),
  [`ADR 0006`](../../decisions/0006-autenticacion-demo.md),
  [`ADR 0007`](../../decisions/0007-extensiones-operacionales-por-bandera.md)
- Especificación del MVP y pruebas: [`docs/plans/2026-12-05-mvp-cuadrillas.md`](../../plans/2026-12-05-mvp-cuadrillas.md)
- Slug del MVP: [`docs/work/mvp-cuadrillas/`](../../work/mvp-cuadrillas/)
- Guías: [`verificacion-api`](../../guides/verificacion-api.md),
  [`integracion-backend`](../../guides/integracion-backend.md),
  [`canal-whatsapp-live`](../../guides/canal-whatsapp-live.md)
- Backlog: [`BACKLOG.md`](../../../BACKLOG.md)
