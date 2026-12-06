# PLAN — release-core-or

**Slug** `release-core-or` · **Rama** `feat/release-core-or` · **Base** `origin/develop`  
**Responsable** Backend transaccional, investigación de operaciones y contratos comunes

## Objetivo

Entregar una versión local integrable del Core y F05/F07/F08/F14/F15. Validar los flujos por HTTP y en SQLite tras reinicio, comprobar los invariantes bajo concurrencia y comparar el solver contra un oráculo independiente. Cada requisito tendrá evidencia vinculada a un SHA. Una prueba fallida, una autorización pendiente o una integración sin evidencia impide declarar cerrado el requisito.

## Alcance

- Identidad, consentimiento, sesiones, propiedad y separación por tenant.
- Faenas, condiciones, asignaciones, cupos, disponibilidad, transporte, recuperación, outbox, jobs y CSV.
- Snapshots, optimización, recuperación, What-If prescriptivo y económico, simulación y contratos comunes.
- Web, agentes LLM, Pasaporte, Confianza, Proof y WhatsApp pertenecen a los demás frentes. Este slug consume sus contratos existentes.

## Fuentes y decisiones

Leer `AGENTS.md`, `docs/README.md`, los ADR 0002–0008 y sus estados, las propuestas de `docs/work/mvp-cuadrillas/{features,backend}/` y los antecedentes archivados pertinentes. Contrastar cada requisito con servicios, migraciones, rutas y pruebas. Mantener la precedencia de los ADR sobre propuestas.

| Tema | Decisión para este release |
|---|---|
| Cupos | ADR 0003 D1–D4. La oferta no consume plaza. La aceptación explícita y el recibo se registran atómicamente. |
| B-130 | D2 ya autoriza el segundo escalón. Primero espera por recepción del SÍ y desempate por ID. Luego compatibles sin respuesta, con desempate por ID. Un score no desplaza a quien está en espera. |
| Reservas | `RESERVADA` que consume capacidad contradice D1. Documentar propuesta de ADR con TTL, transporte, conversión, liberación y recuperación. Requiere aprobación antes de añadir estado, bandera o migración. |
| Cuentas | ADR 0006 cubre credenciales preaprovisionadas y sesiones demo. Diseñar y documentar la extensión de registro y aprovisionamiento con límites claros de identidad, tenant y rol. Validar con coordinación quién puede emitir altas y si se autoriza el registro autónomo antes de exponerlo. B-131 avanza de forma independiente. |
| Extensiones operacionales | ADR 0007. `OPTIMIZED_WAVES_ENABLED`, `WHAT_IF_APPLY_ENABLED` y `BACKGROUND_JOBS_ENABLED` conservan sus defaults apagados. Probar ambos modos de configuración con datos sintéticos. |
| Solvers | Conservar formulación, objetivos, prioridades, parámetros y artefactos F15. Cualquier cambio requiere caso reproducible y prueba de regresión. |

## Propiedad y coordinación

Este reparto explicita el alcance de la solicitud. Las rutas disputadas requieren coordinación antes de editar.

| Área | Propiedad del Core/OR |
|---|---|
| Core | `app/backend/yunta/auth/`, `services/{workers,faenas,assignments,recovery,common}.py`, `domain/`, `jobs/` y seed de sesión legacy en `demo/fixtures.py`. |
| Contratos comunes | `main.py`, `config.py`, `api/{auth_routes,routes,deps,schemas,openapi,demo_routes,demo_projections,engines_routes}.py` y `contracts/`. En archivos mixtos, cambios solo en bloques Core/OR o registro común coordinado. |
| Matemática | `engines/{snapshot_builder,optimizer_adapter,recovery_adapter,what_if_adapter}.py`, `optimization/{yunta_opt,yunta_what_if,simulation}/` y sus pruebas. |
| Persistencia y QA | Reservar `009` para necesidad demostrada del Core y anunciar la reserva antes de crear el archivo. Migraciones 001–008 inmutables. Pruebas y documentación propias del slug. |
| Fronteras | `app/web/`, `voice/`, canales y webhooks, agentes, `passport_routes.py`, `services/passport.py`, adaptadores de Confianza/Proof y `optimization/yunta_confianza/` quedan fuera. |

Antes de cambiar un contrato compartido, publicar en el handoff el método y la ruta, DTO, rol y propiedad, estados, evento, errores, semántica de idempotencia y compatibilidad. Conservar consumidores y firmas vigentes. Integrar contratos de los otros frentes localmente cuando estén disponibles. La integración a ramas compartidas requiere autorización.

## Tareas y pruebas de aceptación

| Unidad | Implementación y aceptación |
|---|---|
| T1 · Línea base y trazabilidad | Inventariar los diez requisitos solicitados con ADR → servicio → ruta/DTO → persistencia/evento → consumidor → prueba. Ejecutar suites existentes antes de modificar lógica y conservar fallos de base identificados. |
| T2 · Identidad y B-131 | Verificar cookies, credenciales, alcance y revocación. La misma credencial legacy revocada debe permanecer revocada al reiniciar con la misma SQLite y configuración. Separar rotación autorizada de seed de arranque y preservar sesiones normales. Verificar duplicados, colisiones y altas concurrentes cuando se apruebe el contrato de alta. Rol y tenant se determinan en servidor. |
| T3 · Faenas y términos | Completar transiciones y políticas de terminales acordadas. Rechazar versiones obsoletas. Definir las condiciones materiales con el contrato vigente y crear versión inmutable y nueva aceptación. Probar carrera entre una edición y un SÍ, efecto sobre ofertas, espera, compromisos y recibos, repetición y rollback. Preservar el historial de aceptación y auditar cada cambio. |
| T4 · Invariantes transaccionales | En conexiones SQLite independientes, verificar último cupo, recurso compartido, traslapes, expiraciones en el límite, idempotencia con mismo y distinto payload, historia de eventos y consistencia del outbox. Inyectar fallo controlado y comprobar rollback. Probar reinicio desde base con estado real de prueba y reintentos de despacho. |
| T5 · F07 y B-130 | Revalidar dentro de la escritura elegibilidad, consentimiento, capacidad, disponibilidad, transporte, compromisos y cutoff. Mantener el orden de espera y permitir segundo escalón solo al agotarlo. Distinguir no respuesta de rechazo o exclusión. Casos obligatorios con dos jobs simultáneos, expiración, rechazo, opt-out posterior, empate, reinicio, duplicación y vacante ocupada por otra vía. |
| T6 · Snapshot y F05 | Leer estado consistente, reglas de disponibilidad activas, competencias, pago en unidad comparable y consentimiento con alcance por faena. Usar tiempos y recursos de la alternativa real elegida y representar datos desconocidos de forma explícita. Contrastar preferencias blandas contra restricciones duras y evitar que una lista de espera habilite contacto en otra faena. Verificar con enumeración de instancias pequeñas, fixture adversarial y casos con múltiples transportes. |
| T7 · F08/F14 y ejecución | Usar el mismo snapshot/solver. Verificar comparación y supuestos económicos explícitos, sensibilidad, punto de equilibrio y persistencia. Despacho y apply con aprobación, dueño, versión, hash, idempotencia y revalidación dentro de la misma transacción de mutación. Un plan obsoleto o una intervención inválida deja cero escrituras parciales. Probar conflictos mutuos entre apply, cierre de faenas y despacho. |
| T8 · F15 | Repetir un experimento con semilla, configuración y versión fijadas. Contrastar manifiesto, CRN, tuning/holdout, baselines, ablaciones, invariantes y resultados de la API. Preservar los artefactos de referencia y registrar cualquier diferencia explicada. |
| T9 · Integración final | Validar continuidad, jobs apagados/activados, CSV con propiedad y neutralización de fórmulas, OpenAPI y regresión HTTP. Ejecutar flujo sintético de sesión → faena → propuesta → oferta → aceptación → cancelación → recuperación → exportación. Repetir los puntos de persistencia tras reinicio y revisar el diff con los dueños de contratos. |

## Riesgos y controles

| Riesgo | Control |
|---|---|
| Validación fuera de la transacción | Lectura y escritura bajo la misma unidad crítica. Verificación con conexiones independientes y versiones esperadas. |
| Consentimiento extrapolado o viaje estimado sin datos | Alcance de consentimiento explícito y pruebas por faena. Contrato para datos desconocidos y diagnóstico visible. |
| Conflicto de migración o contrato | Acordar numeración y ownership. Usar copias sintéticas para comprobar upgrade, checksum y reapertura. |
| Sesiones legacy reactivadas por seed | Regresión con reinicio real del ciclo de aplicación sobre el mismo archivo de prueba. |
| Suite verde con obligaciones sin cubrir | Matriz por requisito con prueba concreta. Registrar deuda, fallos y condiciones externas por separado. |

## Puerta de cierre

1. Backend completo, optimización completa, contratos HTTP, concurrencia y upgrade incremental verificados en la revisión candidata.
2. Para cada obligación, evidencia positiva y casos límite aplicables. Matriz con resultado y SHA exacto, comandos, cantidades y bloqueos.
3. Sin regresiones de invariantes ni fallos abiertos del alcance autorizado. Revisión cruzada de ownership, DTO y migraciones antes de ofrecer la rama para integración.
