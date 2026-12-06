# HANDOFF — seleccion-proyecto

> **Archivado el 2026-12-06.** Cierre administrativo sin evidencia consolidada
> ([ADR 0005](../../decisions/0005-cierre-seleccion-sin-evidencia.md)). La validación sigue como deuda
> B-002/B-010 en `BACKLOG.md`.
>
> Máximo ~175 líneas. No es bitácora.

**Slug:** `seleccion-proyecto` · **Actualizado:** `2026-12-05` · **Sesión:** encuestas, roles y apertura del MVP
**Rama / base:** `develop` · **Repositorio:** `yunta`

## Objetivo

Validar con usuarios la dirección elegida —coordinación de cupos y recuperación de cuadrillas—, decidir su
continuidad o fallback y transferir una especificación ejecutable al primer slug de implementación.
AgroRecovery queda como fallback.

## Estado actual

- **Git:** `develop` sincronizada con `origin/develop`. La v6 con nombres de integrantes permanece fuera
  de Git.
- **Validación:** dos formularios públicos activos; Tomás coordina su aplicación con compañeros y
  contactos. No hay respuestas consolidadas todavía.
- **Equipo:** roles técnicos y Product Owner se confirman en la reunión de arranque de `mvp-cuadrillas`.
  Tomás es candidato a PO; no está asignado.
- **Implementación:** nuevo slug [`mvp-cuadrillas`](../mvp-cuadrillas/HANDOFF.md) abierto en paralelo para
  MVP, demo, pitch y despliegue. Sin código ni stack todavía.
- **Pendiente inmediato:** revisar privacidad de formularios, obtener respuestas elegibles, conversar con
  los tres perfiles y probar el canal real entre dos teléfonos.
- **Pendiente de autorización:** push a `main`. El push a `develop` no requiere autorización adicional.

### Estado por fase

| Fase | Estado | Nota |
|---|---|---|
| Base abierta | Publicada | Repo público con documentación y workflow |
| Validación | Parcial | Formularios activos; sin respuestas ni entrevistas consolidadas |
| Selección | Elegida, sin validar | ADR 0002; continuidad pendiente de evidencia |
| MVP | Abierto para implementación | `mvp-cuadrillas`; sin stack, código ni demo todavía |

### Deudas con fecha

| Deuda | Revisión | Responsable | Criterio de cierre |
|---|---|---|---|
| Revisar privacidad y sesgo de formularios | Antes de difusión masiva | Gabriel y Tomás | Sin correos, archivos ni identificadores; respuestas fuera de Git |
| Aplicar encuestas y consolidar elegibles | 2026-12-06 | Tomás y Álvaro | Respuestas agregadas, denominador y limitaciones registradas |
| Validar dolor con tres perfiles | 2026-12-06 | Matías y Tomás | Una conversación por perfil, incluido agricultor/INDAP |
| Probar canal real | 2026-12-06 | Miguel | Oferta, aceptación y cancelación entre dos teléfonos |
| Validar marca Yunta | 2026-12-12 | Producto e investigación | Resultado INAPI/Markip y alternativa |
| Confirmar fuentes y ofertas vigentes | 2026-12-19 | Gabriel | Fuente primaria y fecha por cada dato usado |

## Completado en esta sesión

- Formularios de trabajadores y contratistas documentados en `docs/guides/validacion-usuarios.md`, con
  reglas de aplicación, privacidad y análisis agregado.
- Modelo inicial de cobertura para Matías, Tomás, Miguel, Álvaro y Gabriel; los roles definitivos y el PO
  se confirman en la reunión de `mvp-cuadrillas`.
- Criterios de cierre del slug y traspaso al primer slug de implementación añadidos al plan.
- Backlog actualizado con revisión de formularios y validación comercial.
- `mvp-cuadrillas` abierto con alcance de MVP, demo, pitch y despliegue; redes en trabajo posterior.

**No se añadieron respuestas, nombres de encuestados ni datos personales.** No se implementó producto.

## Verificación real

| Verificación | Resultado |
|---|---|
| Formularios públicos | Ambos abren; declaran participación voluntaria, sin nombre ni RUT y uso agregado |
| Enlaces y documentos | Revisión final del árbol Markdown; 0 destinos rotos |
| Límites de documentos | `PLAN.md` y `HANDOFF.md` bajo sus máximos |
| Datos personales | Solo nombres de pila del equipo; sin contactos, respuestas ni identificadores |
| `gitleaks detect --no-git` | Sin hallazgos |
| `git diff --check` | OK |
| Aplicación/build | No aplica: cambio documental |

**No verificado:** configuración privada de los formularios, elegibilidad de quienes responderán,
representatividad, entrevistas, canal, Croma, precios, formatos de ERP, piloto, marca e impacto.

## Problemas conocidos y bloqueos

1. No hay respuestas ni conclusiones agregadas todavía.
2. Los compañeros o contactos de Tomás solo cuentan si cumplen el perfil del formulario.
3. Falta la conversación con agricultor o referente INDAP.
4. La configuración de privacidad de los formularios no ha sido revisada por el equipo.
5. El canal real y el fallback SMS o llamada siguen sin prueba.
6. No existe ADR de arquitectura o stack; será la primera tarea del slug de implementación.
7. La marca, el piloto, el pagador y la disposición de pago siguen sin validar.

## Siguiente acción

`[equipo]` — Confirmar el reparto de roles y leer los criterios de cierre del `PLAN.md`.

`[Tomás + Gabriel]` — Revisar configuración y preguntas de ambos formularios antes de difundirlos más.
`[Tomás + Álvaro]` — Aplicar a personas elegibles y consolidar solo resultados agregados y limitaciones.

`[Matías]` — Coordinar una conversación con contratista y otra con agricultor/referente INDAP.

`[Miguel]` — Probar oferta, aceptación y cancelación entre dos teléfonos; clasificar SMS o llamada.

## Criterios para cerrar y transferir

- [ ] Formularios revisados y aplicados; respuestas elegibles, denominador y limitaciones documentados.
- [ ] Al menos una conversación por perfil, con evidencia reciente y concreta.
- [ ] Canal real probado; SMS o llamada clasificados como disponibles, limitados o descartados.
- [ ] Resultados agregados incorporados a `docs/knowledge/` sin datos personales.
- [ ] Nuevo ADR de resultado y continuidad: seguir, ajustar o activar AgroRecovery.
- [ ] Roles y responsable técnico del siguiente slug confirmados por el equipo.

Al completar esas puertas, mover este slug a `docs/archive/`, actualizar índice y `CHANGELOG.md`.
`docs/work/mvp-cuadrillas/` ya está abierto; recibe el ADR de stack, fixtures, pruebas e implementación. No
se exige implementar el MVP para cerrar selección, pero tampoco se declara validada sin evidencia.

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md, docs/work/seleccion-proyecto/HANDOFF.md,
docs/work/mvp-cuadrillas/HANDOFF.md, el ADR 0002, la especificación del MVP,
docs/guides/validacion-usuarios.md y docs/knowledge/estrategia-comercial.md. Retoma la revisión de
formularios, la validación con los tres perfiles y el canal real. No cierres selección sin evidencia
agregada; la implementación avanza en mvp-cuadrillas con datos sintéticos.
```

## Referencias

- Plan y roles: `PLAN.md`
- Implementación activa: `docs/work/mvp-cuadrillas/HANDOFF.md`
- ADR: `docs/decisions/0002-seleccion-coordinacion-cuadrillas.md`
- MVP: `docs/plans/2026-12-05-mvp-cuadrillas.md`
- Instrumentos y privacidad: `docs/guides/validacion-usuarios.md`
- Canvas e hipótesis: `docs/knowledge/estrategia-comercial.md`
- Contexto: `docs/PROJECT_CONTEXT.md`
- Reglas: `AGENTS.md`
