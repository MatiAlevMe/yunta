# HANDOFF — seleccion-proyecto

> Máximo ~175 líneas. No es bitácora.

**Slug:** `seleccion-proyecto` · **Actualizado:** `2026-12-05` · **Sesión:** delta de la v6 y canvas comercial
**Rama / base:** `docs/estrategia-comercial` → `develop` · **Repositorio:** `yunta`

## Objetivo

Validar con usuarios la dirección elegida —coordinación de cupos y recuperación de cuadrillas— y dejar
un MVP ejecutable de un solo flujo. AgroRecovery queda como fallback.

## Estado actual

- **Git:** revisión implementada en `docs/estrategia-comercial`; se integra a `develop` al cerrar la
  sesión. La v6 con nombres de integrantes permanece fuera de Git.
- **Documentación:** ADR, especificación del MVP, canvas como PNG original más resumen de hipótesis,
  evaluación bidireccional diferida, índices, plan y backlog actualizados.
- **Decisiones:** evaluación bidireccional fuera del P0; demo de dos faenas y piloto futuro de una;
  audio en P1; “lista de confirmados” en vez de nómina; OMIL y gremios como prospectos.
- **Pendiente inmediato:** validar con los tres perfiles y probar oferta, aceptación y cancelación entre
  dos teléfonos.
- **Pendiente de autorización:** push a `main`. El push a `develop` no requiere autorización adicional.

### Estado por fase

| Fase | Estado | Nota |
|---|---|---|
| Base abierta | Publicada | Repo público con documentación y workflow |
| Validación | Pendiente | Hay acceso a empleador, trabajadores y agricultor/INDAP |
| Selección | Elegida, sin validar | ADR 0002; dirección y fallback documentados |
| MVP | Especificado, no implementado | Requiere canal probado y ADR de stack |

### Deudas con fecha

| Deuda | Revisión | Responsable | Criterio de cierre |
|---|---|---|---|
| Validar dolor con tres perfiles | 2026-12-06 | Producto e investigación | Una conversación por perfil o limitación registrada |
| Probar canal real | 2026-12-06 | Voz y canales | Oferta, aceptación y cancelación entre dos teléfonos |
| Validar marca Yunta | 2026-12-12 | Producto e investigación | Resultado INAPI/Markip y alternativa |
| Confirmar fuentes y ofertas vigentes | 2026-12-19 | Agentes y datos | Fuente primaria y fecha por cada dato usado |

## Completado en esta sesión

- Contraste del delta de la v6 con el ADR 0002 y el MVP, sin reelegir proyecto.
- Evaluación bidireccional diferida con riesgos legales, de sesgo, privacidad y agregación, más puertas
  post-MVP.
- Canvas incorporado como PNG original y resumen Markdown marcado como hipótesis no validada.
- Resolución de una faena de piloto frente a dos de demo, audio P1, lista de confirmados y OMIL como
  prospecto.
- Backlog con validación comercial, evaluación diferida y audio P1; plan e índices actualizados.

**No se añadieron datos personales.** La v6 no se incorporó. No se tocó código, stack, credenciales ni
configuración global de Git.

## Verificación real

| Verificación | Resultado |
|---|---|
| PNG original | SHA-256 idéntico al archivo fuente; 3200 × 2560; sin metadatos de ubicación |
| Enlaces relativos | Revisión final del árbol Markdown; 0 destinos rotos |
| Límites de documentos | `PLAN.md` 188 y `HANDOFF.md` dentro del máximo; resumen comercial bajo 1000 líneas |
| Afirmaciones y datos personales | Archivos nuevos sin nombres de integrantes, precios inventados, nómina externa ni alianzas |
| `gitleaks detect --no-git` | Sin hallazgos |
| `git diff --check` | OK |
| Aplicación/build | No aplica: cambio documental y asset |

**No verificado:** entrevistas, canal, SMS o llamada, Croma, competidores, precios, formatos de ERP,
piloto, marca, evaluación segura e impacto del producto.

## Problemas conocidos y bloqueos

1. La dirección está elegida, pero no validada con usuarios.
2. El canal real no se ha probado; sin él, el ciclo queda simulado.
3. SMS o llamada sin datos no está verificado.
4. No existe ADR de arquitectura o stack.
5. La marca Yunta no está validada y el nombre comercial sigue pendiente.
6. No hay código, fixtures ni demo ejecutable todavía.
7. No se puede prometer compatibilidad con ERP, nómina, Croma ni verificación de contratistas.
8. La evaluación bidireccional requiere ADR, revisión legal y puertas de privacidad y equidad.
9. El canvas no prueba piloto, pagador, disposición de pago, aliados ni costos.

## Siguiente acción

`[manual: usuario]` — Realizar las conversaciones de validación y la prueba de canal entre dos teléfonos.
Registrar solo conclusiones agregadas y resultados técnicos fuera de Git.

`[agente]` — Cuando existan resultados de validación y canal, preparar el ADR de arquitectura y stack.
No implementar evaluación bidireccional, audio ni integraciones externas sin sus puertas.

## Criterios de aceptación pendientes

- [ ] Al menos una conversación por perfil y conclusión agregada.
- [ ] Oferta, aceptación y cancelación probadas por un canal real.
- [ ] SMS o llamada clasificados como disponibles, limitados o descartados.
- [ ] Pruebas de sobrecupo, doble compromiso, duplicados y reemplazo definidas en el ADR de stack.
- [ ] Arquitectura y stack aprobados.
- [ ] Marca y nombre del producto verificados o reemplazados.
- [ ] MVP implementado y demo ejecutada.

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md, docs/work/seleccion-proyecto/HANDOFF.md, el ADR 0002, la especificación
del MVP y docs/knowledge/estrategia-comercial.md. Retoma la validación con los tres perfiles y la prueba
del canal real. Mantén la evaluación bidireccional, el audio, Croma, la nómina y las exportaciones fuera
del P0. No presentes el canvas como piloto, alianza o modelo validado.
```

## Referencias

- Plan: `PLAN.md`
- ADR: `docs/decisions/0002-seleccion-coordinacion-cuadrillas.md`
- MVP: `docs/plans/2026-12-05-mvp-cuadrillas.md`
- Canvas e hipótesis: `docs/knowledge/estrategia-comercial.md`
- Evaluación diferida: `docs/knowledge/coordinacion-cuadrillas.md`
- Contexto: `docs/PROJECT_CONTEXT.md`
- Reglas: `AGENTS.md`
