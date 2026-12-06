# decisions/ — decisiones y ADR

- Convención: `NNNN-tema.md`, con números consecutivos y tema ASCII.
- Cada ADR incluye contexto, alternativas, decisión y consecuencias.
- Una decisión vigente se enlaza desde `PROJECT_CONTEXT.md` cuando cambia el contrato.
- No se reescribe una decisión: si cambia, se crea otra que la reemplace.
- No guarda estado ni bitácora.

| ADR | Decisión |
|---|---|
| [`0001-base-publica.md`](0001-base-publica.md) | Nombre, licencia, alcance y atribución de la base |
| [`0002-seleccion-coordinacion-cuadrillas.md`](0002-seleccion-coordinacion-cuadrillas.md) | Dirección del MVP, alcance acotado, puertas y fallback |
| [`0003-arquitectura-mvp-cuadrillas.md`](0003-arquitectura-mvp-cuadrillas.md) | Stack Python/FastAPI, SQLite, WhatsApp, PWA, voz opcional y hosting en Railway |
| [`0004-alcance-ampliado-por-etapas.md`](0004-alcance-ampliado-por-etapas.md) | La visión ampliada es hoja de ruta por etapas; el P0 sigue congelado y sus especificaciones viven en el slug |
| [`0005-cierre-seleccion-sin-evidencia.md`](0005-cierre-seleccion-sin-evidencia.md) | Cierre administrativo de selección sin evidencia consolidada; deuda de validación abierta |
| [`0006-autenticacion-demo.md`](0006-autenticacion-demo.md) | Login demo con usuarios, contraseñas hasheadas, roles y sesiones persistidas en SQLite; no es autenticación de producción |
| [`0007-extensiones-operacionales-por-bandera.md`](0007-extensiones-operacionales-por-bandera.md) | Banderas fail-closed aceptadas para olas F05, aplicación What-If, LLM, jobs autónomos y Croma; todas permanecen apagadas por defecto |
| [`0008-voz-habilitada-en-demo.md`](0008-voz-habilitada-en-demo.md) | El entorno de demo mantiene la voz activa; precisa D23 y conserva eco escrito, sin rutas HTTP ni retención de audio |
| [`0009-orquestacion-agentes-opencode.md`](0009-orquestacion-agentes-opencode.md) | OpenCode nativo orquesta el flujo de desarrollo; Gentle AI se adopta como método, no como dependencia |
| [`0010-etapa-confianza-verificacion-yunta-proof.md`](0010-etapa-confianza-verificacion-yunta-proof.md) | Autoriza implementar y probar confianza, verificación, Proof, evaluación bilateral y offline con datos sintéticos y puertas para datos reales |
