# PLAN — motor-confianza

**Slug** `motor-confianza` · **Actualizado** 2026-12-06
**Repositorio** Yunta · **Rama/base** `feat/motor-confianza` desde `origin/develop`

## Objetivo

Entregar un motor que responda qué afirmación laboral respalda cada evidencia, a quién y a qué
período aplica, quién puede verla y cómo impugnarla. El recorrido verificable va desde el perfil
declarado y una referencia normativa hasta la jornada confirmada por ambas partes y la evaluación
voluntaria. Cada salida se reconstruye con los mismos eventos y una fecha de corte explícita.

## Alcance y precedencia

| Fuente | Aplicación |
|---|---|
| ADR 0002/0003 y plan MVP | Mantienen el corte P0, FIFO, la autoridad del backend y el registro de llegada existente. |
| ADR 0004 | Autorizar la etapa en ADR o especificación aprobada antes de BUILD. Activar funciones sensibles o datos reales requiere además revisión legal y de privacidad. |
| Integración backend, sucesora de 18/19 | Manda para estados, API, persistencia y eventos. Este slug prepara lógica pura e indica el mapeo a contratos existentes. |
| F09, F13, F10 y F03 | Mandan para evidencia documental y normativa, prueba bilateral, evaluación y perfil declarado. Desarrollo en ese orden, con F03 mínimo desde F09. |
| YOE/F05, F06, F07 y F08 | Los motores de asignación y recuperación conservan su política. Confianza carece de salida de ranking, cupo o decisión de contratación. |
| F15 y F17 | Demo con procedencia visible. Contar confirmación, llegada y jornada bilateral por separado. Cualquier evidencia dinámica de impacto requiere su propia prueba. |

**Dentro:** lógica pura en `optimization/yunta_confianza/`, biblioteca estándar, fixtures sintéticos
y pruebas en `optimization/tests/`. Proyecciones por rol, rectificación, apelación y simulación
del contrato de proveedor mediante transporte de prueba inyectado.

**Fuera:** nuevas APIs de Yunta, DB, cambios al backend, canales, scraping, OCR, documentos crudos,
biometría, registros penales, perfiles públicos, sellos de certificación y puntuación laboral.
OR-Tools, objetivos de YOE y OPTIMIZED_WAVES corresponden a decisiones de los motores existentes.

## Diseño del motor

- **Registro por afirmación.** Identidad declarada, documento revisado, referencia normativa,
  registro autorizado del contratista y hecho operacional son tipos distintos. Cada registro lleva
  organización, sujeto, clase, propósito, versión, procedencia, fuente original y alcance.
  Conservar fecha de consulta, fecha de datos y vigencia efectiva por separado. El veredicto
  documental requiere decisión explícita de revisor habilitado y evidencia del ámbito correcto.
- **Estados y trazabilidad.** Usar PENDIENTE, EVIDENCIA_REVISADA, REQUIERE_ACLARACION y
  NO_VERIFICABLE según F09. Proyectar vigencia y situación de revisión o disputa en campos
  independientes, con motivos y siguiente acción. Correcciones enlazan versión anterior y
  recalculan las vistas. Eventos repetidos con igual contenido son idempotentes y el mismo ID
  con otro contenido produce conflicto. Las mutaciones declaran versión esperada.
- **Tarjeta bilateral.** Trabajador ve sus estados y la información autorizada del contratista y la
  faena. Contratista ve los estados estrictamente pertinentes a la relación autorizada. El revisor
  ve la cola bajo su propósito. Las vistas excluyen archivos, identificadores del proveedor,
  identidad de evaluadores y señales fuera de alcance. Cada afirmación visible lleva fuente, fecha,
  límites y acción de corrección. El perfil F03 reutiliza referencias versionadas por propósito.
- **Alertas.** Calcular en memoria vencimientos y alertas previstas de 30, 14 y 7 días según
  reloj explícito y política configurable. Producir una clave estable por evidencia, versión,
  vencimiento y umbral. El futuro Core deduplica y envía.

## Croma en F09

La documentación pública de Croma describe [Ley Chile/BCN](https://docs.usecroma.com/guides/chile/leychile)
con búsqueda de normas, artículos y consulta de versiones, y lista dictámenes de la Dirección del
Trabajo en su [catálogo](https://docs.usecroma.com/llms.txt). La primera integración candidata es
Ley Chile. Los dictámenes son una segunda fuente cuando su contrato se pueda comprobar. El acceso
de la cuenta, los créditos y la respuesta autenticada siguen por verificar.

1. Usar consultas normativas de temas predefinidos, jurisdicción y fecha de aplicación. Seleccionar
   una referencia de la fuente original y resolver su versión aplicable. Revisar con una persona
   antes de incorporar la referencia a la tarjeta de una faena.
2. Mapear referencia oficial, identificador y versión de la norma o dictamen, fecha de consulta,
   `as_of` del proveedor cuando exista, alcance y limitaciones. Un resultado de búsqueda orienta
   la revisión. Una cita ausente, una versión ambigua o un resultado vacío deja el tema sin verificar.
3. Limitar solicitudes, tiempo y gasto. Cachear por fuente, consulta normalizada y fecha aplicable,
   con TTL explícito. Separar caché vigente, obsoleta y fixtures. Ante 401, 402, 403, 429, timeout,
   5xx o cambios de esquema, producir un estado degradado con motivo y una referencia curada solo
   cuando corresponda. El proveedor queda fuera del flujo de cupos y del recorrido Proof.
4. Mantener un carril independiente para antecedentes del contratista. En BUILD sintético recibe
   metadatos de una fuente autorizada simulada. Una futura fuente de registro requiere verificar
   cobertura y correspondencia inequívoca de entidad, propósito, permisos y acceso de la cuenta.
   Una búsqueda normativa o una coincidencia por nombre jamás valida un contratista.
5. Validar el contrato en pruebas con respuestas sintéticas y esquema documentado. La prueba
   autenticada posterior usa una consulta normativa pública, sin información de personas ni
   empresas, con presupuesto acotado y credencial inyectada fuera del repo. Registrar la fuente
   original, versión y resultado mínimo sanitizado. Una prueba en vivo requiere autorización
   separada para el proveedor.

## Tareas y puertas de aceptación

| Tarea | Entregable | Evidencia de cierre |
|---|---|---|
| T1 · F09 contratos | Tipos inmutables, política por rol y propósito, comandos versionados y proyecciones reproducibles | Rechazar cruces de organización/sujeto, fuentes sin procedencia, fechas imposibles, conflictos de versión y duplicados divergentes. |
| T2 · F09 fuentes y revisión | Consulta normativa por puerto Croma, documento y registro de contratista sintéticos, alertas, corrección y apelación | Matriz T02–T12 de F09 aplicable al motor. Desconocido, vencido, ambiguo y disputado siguen diferenciados. Evidencia sintética visible y payload de consulta sin PII. |
| T3 · F13 Proof | Consumir referencia de llegada aceptada por el Core. Validar salida, ACK de dos actores distintos sobre la misma versión, disputa y nueva revisión | Y01–Y14 aplicables en memoria. Una llegada o un ACK no suma jornada. Repetición no duplica. Una corrección material invalida los ACK y revierte el conteo previo. Código, captura offline y carreras de DB se prueban en la etapa de integración. |
| T4 · F10 evaluación | Hechos voluntarios por ítem, una evaluación por asignación y dirección, corrección, retiro y agregado sobre jornadas cerradas | E01–E12 aplicables. Denominador solo de SÍ/NO vigentes, excluyendo disputas. Umbral sintético configurable a partir de respuestas y personas distintas. Suprimir conteos y porcentajes bajo umbral, sin devolver registros individuales. |
| T5 · F03 y tarjeta | Vistas por actor y perfil con referencias autorizadas y alcance mínimo, sin ranking | Fixture W01/C01/A oculta campos no autorizados y produce la misma tarjeta al repetir el escenario. |
| T6 · Recorrido y evidencia | Demo sintética desde revisión hasta Proof y evaluación, más una disputa que cambia la proyección | Suite con casos normales y adversariales, reconstrucción determinista y ninguna mutación de F05/F07 o cupos. Ejecutar pytest sobre `optimization/tests` y registrar versión, comando, resultado y límites. |
| T7 · Verificación externa | Prueba mínima de Croma autenticada tras aprobar proveedor y presupuesto | T01 de F09 con referencia original y fecha comprobadas. Resultado y alcance en HANDOFF. |

## Decisiones y riesgos

| Decisión o riesgo | Tratamiento |
|---|---|
| Etapa experimental y ubicación | Proponer `optimization/yunta_confianza/` como biblioteca sin efectos. Registrar autorización según ADR 0004 antes de BUILD. El adaptador backend tiene su propia etapa. |
| Alcance de Croma | Validar cuenta, fuente específica, contrato, términos, permisos y costo antes de permitir tráfico autenticado. Evitar endpoints no pertinentes, en especial búsquedas personales. |
| Reidentificación por ventanas o filtros | Ventanas predefinidas para terceros, mínimo de personas distintas y revisión de reidentificación antes de datos reales. |
| Vigencia falsa o corrección destructiva | Separar vigencia de estado, mantener historial versionado, retirar la afirmación vigente cuando quede impugnada y volver a proyectar tras revisión. |
| Atribuir pago o cumplimiento a un ACK | Dos ACK comprueban acuerdo operacional sobre el resumen. La respuesta de F10 sobre pago sigue siendo una declaración. |

## Propiedad y registro

Propios: este slug, `optimization/yunta_confianza/` y sus pruebas, más la fila propia del índice.
Fuera de escritura: `app/backend/`, `app/web/`, `voice/`, `docs/plans/`, `docs/decisions/`,
`docs/work/mvp-cuadrillas/` y slugs o código de otros motores. La bitácora pública vive en
`CHANGELOG.md`. Integrar en `develop` según la autorización vigente de AGENTS.md.
