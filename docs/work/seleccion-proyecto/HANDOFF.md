# HANDOFF — seleccion-proyecto

> Máximo ~175 líneas. No es bitácora.

**Slug:** `seleccion-proyecto` · **Actualizado:** `2026-12-05` · **Sesión:** creación de la base pública
**Rama / base:** `develop` · **Repositorio:** `yunta`

## Objetivo

Dejar una base pública verificable y una siguiente acción concreta para validar y elegir una dirección
de producto Track 4.

## Estado actual

- **Git:** `main` y `develop` sincronizados; el trabajo nuevo parte desde `develop`. El repositorio
  público sigue en <https://github.com/MatiAlevMe/yunta>.
- **Documentación:** README, reglas, contexto, roadmap, track y rúbrica, investigación, ocho
  candidatos, coordinación de cuadrillas, competencia, capa de ejecución, FireGuard,
  offline/internacionalización, NFC, patrones de agentes, guías, plantillas y ADR inicial.
- **Decisiones:** Yunta; MIT; documentación sin aplicación; atribución por roles; comparación abierta;
  corte vertical para cualquier MVP; WhatsApp no se presenta como offline; Croma no certifica.
- **Pendiente inmediato:** evaluar la hipótesis de coordinación de cuadrillas y validar con los tres
  perfiles; comprobar canales y fuentes.
- **Pendiente de autorización:** push a `main`; push a `develop` no requiere autorización adicional.

### Estado por fase

| Fase | Estado | Nota |
|---|---|---|
| Base abierta | Publicada | Repo público con documentación y workflow |
| Validación | Pendiente | Hay acceso a empleador, trabajadores y agricultor/INDAP |
| Selección | Pendiente | No hay candidato ganador |
| MVP | Fuera de alcance | Requiere decisión previa |

### Deudas con fecha

| Deuda | Revisión | Responsable | Criterio de cierre |
|---|---|---|---|
| Validar dolor con tres perfiles | 2026-12-06 | Producto e investigación | Una conversación por perfil o limitación registrada |
| Validar marca Yunta | 2026-12-12 | Producto e investigación | Resultado INAPI/Markip y alternativa |
| Confirmar fuentes y ofertas vigentes | 2026-12-19 | Agentes y datos | Fuente primaria y fecha por cada dato usado |

## Completado en esta sesión

- Investigación de Chile separando hechos, observaciones e hipótesis.
- Comparación de ocho candidatos y matriz de rúbrica.
- Capa de ejecución rural, AgroReserve, HarvestGuard y AgroRecovery.
- NFC como interfaz física y sus límites de demo.
- Análisis de competencia y sustitutos.
- Cross-check de FireGuard y decisión de no copiar código AGPL.
- Requisitos de offline y núcleo internacional.
- Guiones de validación y demo.
- Workflow documental adaptado de `work-slug-template`.
- Track 04 y rúbrica transcritos y centralizados.
- Patrones de procesamiento documental, agentes confiables, publicación segura y pruebas.
- Propuesta de coordinación de cuadrillas evaluada como hipótesis, sin elegirla.
- Competencia actualizada con AgroJob, MiEst, Agrik, Yadag y SWARM Engineering, sin tratarla como
  auditoría.

**No se tocó:** FireGuard, código de aplicación, datos personales, credenciales ni configuración global
de Git.

## Verificación real

| Verificación | Resultado |
|---|---|
| Repositorio público | Creado y publicado en <https://github.com/MatiAlevMe/yunta> |
| Estructura documental | Creada según el mapa de `docs/README.md` |
| Aplicación/build | No aplica: base documental |
| Enlaces relativos | 0 destinos rotos |
| Placeholders | Solo en `docs/templates/` |
| Datos personales | Sin nombres del equipo, RUT, teléfonos, correos ni rutas locales |
| `git diff --check` | OK en los commits publicados |
| `gitleaks` | Ejecutado antes de la publicación final |

**No verificado:** funcionamiento de APIs, canales SMS/llamada, NFC en dispositivos, disponibilidad de
ofertas, marca Yunta, resultados de entrevistas y calidad de los competidores.

## Problemas conocidos y bloqueos

1. No hay candidato elegido ni especificación de MVP.
2. La marca Yunta no está validada y el nombre del producto sigue pendiente.
3. No se probó todavía ningún canal ni fuente en vivo.
4. La propuesta de coordinación de cuadrillas usa WhatsApp, que requiere datos y no cubre L1 ni señal.
5. Las cifras y metas de la propuesta interna requieren fuente primaria y medición propia.
6. Cualquier prevalidación de contratistas requiere revisión legal y de privacidad.
7. La demo requerirá datos sintéticos si no hay ofertas o casos reales disponibles.

## Siguiente acción

`[manual: usuario]` — Validar el problema de coordinación de cuadrillas con un empleador, un trabajador
de temporada y un agricultor o referente INDAP, usando la guía de validación. Guardar notas anónimas
fuera de Git y traer solo conclusiones agregadas.

`[agente]` — Con las conclusiones, evaluar la hipótesis de coordinación de cuadrillas, actualizar la
matriz y proponer un ADR de selección con una dirección recomendada y un fallback. No implementar
código todavía.

## Criterios de aceptación pendientes

- [ ] Al menos una conversación por perfil.
- [ ] Fuentes y canales clasificados como disponibles, limitados o descartados.
- [ ] Hipótesis de coordinación de cuadrillas evaluada sin prometer piloto.
- [ ] Candidato y fallback elegidos con razón documentada.
- [ ] Especificación del MVP aprobada.
- [ ] Marca y nombre del producto verificados o reemplazados.

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md y docs/work/seleccion-proyecto/HANDOFF.md.
Acción manual: valida el problema de coordinación de cuadrillas con los tres perfiles y deja notas
anónimas fuera de Git.
Acción de agente: con las conclusiones agregadas, evalúa la hipótesis de coordinación de cuadrillas,
actualiza knowledge/candidatos.md y propone un ADR de selección con una dirección recomendada y un
fallback; no implementes código todavía.
Si el prompt y el handoff discrepan, manda el handoff. Confirma la acción manual antes de ejecutar.
```

## Referencias

- Plan: `PLAN.md`
- Contexto: `docs/PROJECT_CONTEXT.md`
- Roadmap: `docs/ROADMAP.md`
- Reglas: `AGENTS.md`
