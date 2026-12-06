# Yunta — paquete de especificaciones funcionales para agentes

**Versión:** propuesta integral competitiva, 2026-12-06  
**Repositorio:** `MatiAlevMe/yunta` · base inspeccionada: `develop`, árbol `552faf405f90b02f6aaad14fc33249b2b476b7f1` (no confundir con SHA de commit).  
**Objetivo:** maximizar jornadas efectivamente realizadas con los recursos disponibles; reducir incertidumbre y trabajo administrativo; demostrar creatividad, funcionalidad, impacto y complejidad técnica con evidencia.

## Estado y autoridad

Esto es una **propuesta de ampliación funcional**, no un nuevo P0 aprobado ni instrucciones que sustituyan `AGENTS.md`. El ADR 0002 y el MVP aprobado congelan un flujo menor. El usuario solicitó deliberadamente especificar la visión amplia, independiente de `docs/work/mvp-cuadrillas/PLAN.md`. Antes de integrar funcionalidades excluidas, el equipo debe aprobar el cambio de alcance/ADR y registrar un slug de trabajo conforme al repositorio. Dependencias, servicios externos, migraciones destructivas y publicación estable requieren las autorizaciones de `AGENTS.md`. No ejecutar nada destructivo ni publicar secretos. No presentar estos archivos como software existente.

**Ubicación y precedencia:** este paquete vive en `docs/work/mvp-cuadrillas/features/` por decisión del
[`ADR 0004`](../../../decisions/0004-alcance-ampliado-por-etapas.md). No es un ADR ni una especificación
aprobada. Para arquitectura, persistencia, estados, API, eventos y QA manda
[`../backend/INTEGRACION_BACKEND.md`](../backend/INTEGRACION_BACKEND.md); para proveedores y extensiones,
[`../backend/PROVEEDORES_Y_EXTENSIONES.md`](../backend/PROVEEDORES_Y_EXTENSIONES.md). Ante cualquier
contradicción con los ADR 0002, 0003 o 0004, mandan los ADR.

En el árbol revisado existe un módulo Python `voice/` con FastAPI, Pydantic, HTTPX, endpoints STT/TTS y `tests/test_voice.py`; no se observó aún un backend de dominio, motor, frontend ni adaptadores de mensajería. El handoff anterior es parcialmente anterior al código de voz. No se ejecutaron pruebas, no se verificaron proveedores en vivo y no se modificó GitHub. El stack de dominio y las rutas nuevas son propuestas compatibles con lo que existe, no decisiones ya aprobadas.

## Lectura y asignación

Cada agente lee `AGENTS.md` y `01_CONTRATOS_COMUNES.md` antes de su feature; no debe implementar otro dominio ni cambiar contratos sin coordinar. Las especificaciones son complementarias: una única fuente de estado, un único motor, un único registro de eventos y un único frontend; no crear 15 microservicios. Integrador confirma contratos y adaptadores primero, asigna responsables según disponibilidad real. Los roles de aquí son responsabilidades, no asignaciones personales confirmadas.

| Archivo | Responsable técnico sugerido | Dependencias funcionales | Prioridad competitiva |
|---|---|---|---|
| [02_Agente_WhatsApp_Voz.md](02_Agente_WhatsApp_Voz.md) | canales/voz + agentes | 03, 04, 06, 07 | A |
| [03_Perfil_Laboral.md](03_Perfil_Laboral.md) | backend + agentes | contratos | B habilitante |
| [04_Gestion_Faenas.md](04_Gestion_Faenas.md) | backend + agentes | contratos | A habilitante |
| [05_Optimizador_Multifaena.md](05_Optimizador_Multifaena.md) | optimización | 03, 04, 06 | A |
| [06_Cupos_Reservas_No_Viajes.md](06_Cupos_Reservas_No_Viajes.md) | backend | 03, 04 | A crítica |
| [07_Recuperacion_Continuidad.md](07_Recuperacion_Continuidad.md) | backend + optimización | 05, 06 | A |
| [08_What_If_Prescriptivo.md](08_What_If_Prescriptivo.md) | optimización + frontend | 05, 06, 07 | A |
| [09_Confianza_Croma.md](09_Confianza_Croma.md) | agentes + backend | 03, 04 | B diferenciadora |
| [10_Evaluacion_Bilateral.md](10_Evaluacion_Bilateral.md) | backend + frontend | 04, 06, 13 | B diferenciadora |
| [11_Dashboard_Operacional.md](11_Dashboard_Operacional.md) | frontend | 04–10, 12–15 | A |
| [12_Exportacion_Nomina.md](12_Exportacion_Nomina.md) | backend + frontend | 04, 06, 13 | C soporte |
| [13_Yunta_Proof.md](13_Yunta_Proof.md) | backend + frontend | 06, 16 | B de alto impacto |
| [14_What_If_Economico.md](14_What_If_Economico.md) | optimización + frontend | 08 | B de alto impacto |
| [15_Simulacion_Impacto.md](15_Simulacion_Impacto.md) | optimización + QA | 05–08, 13, 14 | A |
| [16_Offline_Sincronizacion.md](16_Offline_Sincronizacion.md) | frontend + backend | 06, 13 | A transversal |
| [17_INTEGRACION_Y_DEMO.md](17_INTEGRACION_Y_DEMO.md) | integrador + QA | todos | A |

**A** = prioridad recomendada para núcleo y evidencia; **B** = extensión de alto valor si A funciona; **C** = soporte, no sacrificar el ciclo central por esto. No es una modificación del P0 vigente. La implementación de cada feature empieza con contratos/test doubles, después integración real; no exigir que cada agente espere a que otros terminen para escribir pruebas unitarias. El orden de integración está en 17.

## Rúbrica y principio de producto

El plan táctico interno usa Impacto 35%, Funcionalidad 25%, Creatividad 25%, Complejidad técnica 15%. Las proyecciones 85→94→97 fueron estimaciones conceptuales, no notas del jurado. No prometer 97 ni resultados simulados como reales. Una prueba ejecutada demuestra funcionamiento; impacto se acredita con simulación etiquetada y posteriormente piloto real. El sistema no es marketplace abierto; primera demostración con un contratista, dos faenas y 8–10 personas sintéticas. La asignación la propone un motor determinista; la persona decide. Yunta no paga, no contrata, no certifica, no garantiza asistencia.

## Fuentes del repositorio

- `AGENTS.md`, `docs/PROJECT_CONTEXT.md`, `docs/decisions/0002-seleccion-coordinacion-cuadrillas.md`, `docs/plans/2026-12-05-mvp-cuadrillas.md` (reglas y alcance autorizado).
- `docs/work/blueprint_maestro_completo_yunta_cuadrilla_ai_v5_0.md`, `...v6_0.md`, `...v7_0.md`, `docs/work/blueprint_ejecutivo_cero_humo_yunta_v8_0.md` (propuestas no vigentes, visión integral).
- `docs/work/Reclutadaor potenciado/Cuadrilla_AI_Ficha_Proyecto_Final.md`, `docs/work/plan-tactico-puntaje-cuadrillas.md`, `docs/knowledge/coordinacion-cuadrillas.md`, `docs/knowledge/mentoria-joaquin-lavin-2026-12-05.md`, `docs/knowledge/estrategia-comercial.md`.
- `voice/router.py`, `voice/schemas.py`, `voice/config.py`, `voice/service.py`, `requirements.txt`, `tests/test_voice.py` (código existente a reutilizar).
- Yunta Proof y What-If económico: propuestas posteriores solicitadas en la conversación; no se encontraron implementadas ni aprobadas por ADR.

## Instrucción para iniciar una tarea

Entregar a cada agente su archivo, 01 y 17. Solicitar primero inspección de rama, reporte de divergencias y plan acotado; después implementación en rama corta conforme a `AGENTS.md`, pruebas y handoff. Estos archivos pueden archivarse como propuestas en `docs/knowledge/` tras revisión del equipo; no copiarlos automáticamente a `docs/plans/` como aprobados. Nunca entregar datos reales ni claves a los agentes.
