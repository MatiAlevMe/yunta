# HANDOFF — mvp-cuadrillas

> Máximo ~175 líneas. No es bitácora.

**Slug:** `mvp-cuadrillas` · **Actualizado:** `2026-12-05` · **Sesión:** apertura y arranque
**Rama / base:** `docs/mvp-cuadrillas` → `develop` · **Repositorio:** `yunta`

## Objetivo

Implementar el P0 de coordinación de cupos con dos faenas, datos sintéticos, canal real de texto,
aceptación, cancelación y recuperación; entregar demo de 90 segundos, pitch de 1:30 y despliegue
reproducible. Redes sociales, evaluación, audio y Croma como dependencia quedan fuera.

## Estado actual

- **Git:** documentación de apertura en `docs/mvp-cuadrillas`; se integra a `develop` al cerrar la sesión.
- **Producto:** recomendación confirmada: continuar con el MVP de cuadrillas y no reelegir proyecto.
- **Selección:** `seleccion-proyecto` sigue activo hasta completar evidencia, formularios y canal.
- **Implementación:** no hay código, stack, repositorio desplegado ni rol definitivo todavía.
- **Roles:** se definen en la reunión de arranque. Tomás es candidato a Product Owner por su acceso a
  contactos y contexto de contratistas; no está confirmado.
- **Alcance:** MVP, demo, pitch y despliegue. Redes sociales se difieren a un trabajo posterior.
- **Croma:** candidato para evidencia legal; no es dependencia del P0, no certifica contratistas y requiere
  fuentes, fecha, revisión legal y un ADR antes de integrarse.
- **Pendiente de autorización:** push a `main`, despliegue público y publicación de cuentas o contenidos.

## Próxima reunión del equipo

Objetivo: desbloquear el desarrollo sin fingir que la validación ya terminó.

1. Confirmar Product Owner y roles. Tomás es candidato a PO; el resto se decide por disponibilidad.
2. Confirmar quién lidera stack, canal/despliegue, datos/QA y pitch/growth.
3. Acordar lenguaje, framework, base de datos, proveedor de canal y hospedaje como insumos del ADR.
4. Elegir fecha, audiencia y formato de demo y pitch.
5. Definir qué evidencia mínima cierra `seleccion-proyecto` y quién la consigue.
6. Acordar el alcance exacto de Croma para temas legales y quién hace la revisión.
7. Confirmar que redes sociales queda fuera de este slug y qué persona la explora como insumo.

## Siguiente acción

`[equipo]` — Reunirse y confirmar roles, PO, stack candidato, canal y fecha de demo. Registrar la decisión
en este `HANDOFF.md`.

`[responsable técnico por confirmar]` — Escribir el ADR de arquitectura y stack antes de agregar
dependencias o código.

`[canal por confirmar]` — Probar oferta, aceptación y cancelación entre dos teléfonos. No prometer el canal
hasta tener evidencia.

`[PO por confirmar]` — Coordinar la evidencia que falta para cerrar `seleccion-proyecto`: formularios,
conversaciones y continuidad.

## Decisiones cerradas

- Abrir este slug manteniendo `seleccion-proyecto` activo.
- Implementar MVP, demo, pitch y despliegue; redes en trabajo posterior.
- Datos sintéticos y comparación tradicional etiquetada como simulación.
- Croma como evidencia legal candidata, no certificación ni dependencia del P0.
- No contratos, pagos, nómina, ERP, ranking, audio ni *What-If* en el P0.

## Decisiones pendientes

- Product Owner y roles definitivos.
- Stack, canal, persistencia y despliegue.
- Fecha y formato de demo y pitch.
- Casos de uso legales de Croma y necesidad de revisión externa.
- Evidencia mínima para cerrar selección.
- Futuro slug de lanzamiento y redes.

## Verificación real

| Verificación | Resultado |
|---|---|
| Alcance | Documentado contra ADR 0002, MVP y decisiones de la sesión |
| Roles | Solo propuesta; no hay asignación definitiva |
| Redes y Croma | Fuera del P0; Croma sujeto a evaluación legal |
| Enlaces y documentos | Revisión final del árbol Markdown; 0 destinos rotos |
| Datos personales | Solo nombres de pila del equipo; sin contactos ni respuestas |
| `gitleaks detect --no-git` | Sin hallazgos |
| `git diff --check` | OK |
| Aplicación/build | No aplica: aún no hay código |

**No verificado:** roles, stack, canal, demo, despliegue, Croma, validación, piloto, marca e impacto.

## Problemas conocidos y bloqueos

1. No hay roles ni Product Owner confirmados; la reunión es la primera puerta.
2. No hay ADR de stack; no se debe iniciar código sin él.
3. El canal real no está probado.
4. La validación de selección sigue pendiente y puede ajustar mensajes.
5. No hay código, fixtures, demo ni entorno desplegado.
6. El alcance legal de Croma no está definido.
7. Redes sociales no tiene responsable ni slug todavía.

## Criterios de aceptación pendientes

- [ ] Roles y Product Owner confirmados y registrados.
- [ ] ADR de stack y canal aprobado.
- [ ] Canal real probado entre dos teléfonos.
- [ ] Flujo de dos faenas y recuperación implementado.
- [ ] T-01 a T-10 ejecutadas o limitación registrada.
- [ ] Offline y sincronización demostrados.
- [ ] Demo de 90 segundos y pitch de 1:30 ensayados.
- [ ] Despliegue reproducible con datos sintéticos.
- [ ] `seleccion-proyecto` cerrado y archivado.

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md, docs/work/mvp-cuadrillas/HANDOFF.md y PLAN.md. Después revisa el ADR 0002,
la especificación del MVP, docs/guides/demo.md, docs/guides/publicacion-segura.md y
docs/knowledge/estrategia-comercial.md. Retoma por la reunión de roles y el ADR de stack. Mantén fuera del
P0 evaluación, audio, Croma como dependencia, nómina, ERP y redes sociales. No declares validado el canal
ni el mercado sin evidencia.
```

## Referencias

- Plan y tareas: `PLAN.md`
- Selección activa: `docs/work/seleccion-proyecto/HANDOFF.md`
- ADR de producto: `docs/decisions/0002-seleccion-coordinacion-cuadrillas.md`
- MVP: `docs/plans/2026-12-05-mvp-cuadrillas.md`
- Coordinación y límites: `docs/knowledge/coordinacion-cuadrillas.md`
- Estrategia comercial: `docs/knowledge/estrategia-comercial.md`
- Demo: `docs/guides/demo.md`
- Publicación: `docs/guides/publicacion-segura.md`
- Validación: `docs/guides/validacion-usuarios.md`
