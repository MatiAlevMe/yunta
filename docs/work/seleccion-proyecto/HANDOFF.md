# HANDOFF — seleccion-proyecto

> Máximo ~175 líneas. No es bitácora.

**Slug:** `seleccion-proyecto` · **Actualizado:** `2026-12-05` · **Sesión:** selección y especificación del MVP
**Rama / base:** `docs/seleccion-cuadrillas` → `develop` · **Repositorio:** `yunta`

## Objetivo

Validar con usuarios la dirección elegida —coordinación de cupos y recuperación de cuadrillas— y dejar
un MVP ejecutable de un solo flujo. AgroRecovery queda como fallback.

## Estado actual

- **Git:** la rama documental parte de `develop`; el cambio se integra y publica en `origin/develop`.
- **Documentación:** ADR de selección, especificación del MVP, comparación actualizada, competencia
  corregida, contexto, README, índices y backlog.
- **Decisiones:** coordinación de cupos para un contratista con base propia; dos faenas, 8–10
  trabajadores sintéticos, canal real y recuperación de una cancelación. No es marketplace.
- **Fallback:** AgroRecovery, sujeto a sus propias puertas de usuario y proceso.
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

- Contraste del blueprint de coordinación con páginas oficiales de MiEst, AgroJob, Ganaz, Crew Check,
  Agrik y SWARM.
- Corrección de afirmaciones sobre WhatsApp, *What-If*, mensajería sin app, precios y compatibilidad CSV.
- Decisión de dirección y fallback en `docs/decisions/0002-seleccion-coordinacion-cuadrillas.md`.
- Especificación del P0, escenario, invariantes, pruebas y demo en
  `docs/plans/2026-12-05-mvp-cuadrillas.md`.
- Actualización de candidatos, coordinación, competencia, track, contexto, README, índices, plan y
  backlog.
- Recorte explícito del blueprint: Croma, documentos, voz multilingüe, *What-If*, exportación a ERP,
  contratos y pagos quedan fuera del P0.
- Blueprint marcado como propuesta no vigente y nombres reemplazados por roles.

**No se añadieron datos personales.** No se tocó código de aplicación, FireGuard, credenciales ni
configuración global de Git.

## Verificación real

| Verificación | Resultado |
|---|---|
| Repositorio público | Existente en <https://github.com/MatiAlevMe/yunta> |
| Enlaces relativos | 40 documentos Markdown revisados, 0 destinos rotos |
| Límites de documentos | `PLAN.md` 162 y `HANDOFF.md` 122; ADR 106, MVP 286 y blueprint 177 |
| Datos personales y secretos | Nombres del blueprint reemplazados por roles; sin correos, teléfonos ni RUT en el cambio |
| `gitleaks detect --no-git` | Sin hallazgos |
| `git diff --check` | OK |
| Aplicación/build | No aplica: cambio documental |

**No verificado:** entrevistas, funcionamiento del canal, entrega de SMS/llamada, disponibilidad de
marca, comportamiento de competidores, precios de terceros e impacto del producto.

## Problemas conocidos y bloqueos

1. La dirección está elegida, pero no validada con usuarios.
2. El canal real no se ha probado; sin él, el ciclo queda simulado.
3. SMS o llamada sin datos no está verificado.
4. No existe ADR de arquitectura o stack.
5. La marca Yunta no está validada y el nombre comercial sigue pendiente.
6. No hay código, fixtures ni demo ejecutable todavía.
7. No se puede prometer compatibilidad con ERP, nómina, Croma ni verificación de contratistas.

## Siguiente acción

`[manual: usuario]` — Realizar las tres conversaciones de validación y una prueba de canal entre dos
teléfonos. Registrar solo conclusiones agregadas y resultados técnicos fuera de Git.

`[agente]` — Con las conclusiones y el canal clasificado, redactar el ADR de arquitectura y stack del P0;
si fallan usuario o canal, documentar la activación del fallback AgroRecovery. No implementar antes del
ADR de stack.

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
Lee AGENTS.md, docs/README.md y docs/work/seleccion-proyecto/HANDOFF.md.
Acción manual: valida los tres perfiles y prueba oferta, aceptación y cancelación entre dos teléfonos;
deja solo conclusiones agregadas fuera de Git.
Acción de agente: con esos resultados, redacta el ADR de arquitectura y stack del P0 de coordinación de
cuadrillas o documenta el fallback AgroRecovery; no implementes antes del ADR.
Si el prompt y el handoff discrepan, manda el handoff. Confirma la acción manual antes de ejecutar.
```

## Referencias

- Plan: `PLAN.md`
- ADR: `docs/decisions/0002-seleccion-coordinacion-cuadrillas.md`
- MVP: `docs/plans/2026-12-05-mvp-cuadrillas.md`
- Contexto: `docs/PROJECT_CONTEXT.md`
- Roadmap: `docs/ROADMAP.md`
- Reglas: `AGENTS.md`
