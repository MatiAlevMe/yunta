# HANDOFF — seleccion-proyecto

> Máximo ~175 líneas. No es bitácora.

**Slug:** `seleccion-proyecto` · **Actualizado:** `2026-12-05` · **Sesión:** creación de la base pública
**Rama / base:** `main` · **Repositorio:** `yunta`

## Objetivo

Dejar una base pública verificable y una siguiente acción concreta para validar y elegir una dirección
de producto Track 4.

## Estado actual

- **Git:** repositorio local inicializado y primer commit pendiente al escribir este handoff; remoto
  público en la organización `nightstar73` pendiente de creación y push autorizado.
- **Documentación:** README, reglas, contexto, roadmap, investigación, candidatos, competencia,
  FireGuard, offline/internacionalización, guías, plantillas y ADR inicial.
- **Decisiones:** Yunta; MIT; documentación sin aplicación; atribución por roles; comparación abierta.
- **Pendiente inmediato:** validar con los tres perfiles y comprobar fuentes/canales.
- **Pendiente de autorización:** ninguna acción nueva; el push inicial fue solicitado por el usuario.

### Estado por fase

| Fase | Estado | Nota |
|---|---|---|
| Base abierta | En curso | Repo local creado; publicación pendiente al escribir este archivo |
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

**No se tocó:** FireGuard, código de aplicación, datos personales, credenciales ni configuración global
de Git.

## Verificación real

| Verificación | Resultado |
|---|---|
| Estructura documental | Creada según el mapa de `docs/README.md` |
| Aplicación/build | No aplica: base documental |
| Datos personales | Revisión pendiente antes del push; solo roles públicos |
| Enlaces relativos | Revisión pendiente antes del push |
| `git diff --check` | Pendiente al escribir este handoff |

**No verificado:** funcionamiento de APIs, canales SMS/llamada, disponibilidad de ofertas, marca Yunta,
resultados de entrevistas y calidad de los competidores.

## Problemas conocidos y bloqueos

1. No hay candidato elegido ni especificación de MVP.
2. La marca Yunta no está validada.
3. No se probó todavía ningún canal ni fuente en vivo.
4. El repositorio público no existía al iniciar la sesión.
5. La demo requerirá datos sintéticos si no hay ofertas o casos reales disponibles.

## Siguiente acción

`[manual: usuario]` — Realizar una conversación breve con un empleador, una con un trabajador de
temporada y una con un agricultor o referente INDAP, usando la guía de validación. Guardar notas
anónimas fuera de Git y traer solo conclusiones agregadas.

`[agente]` — Con las conclusiones, actualizar la matriz de candidatos y proponer un ADR de selección
con una dirección recomendada y un fallback, sin implementar todavía.

## Criterios de aceptación pendientes

- [ ] Al menos una conversación por perfil.
- [ ] Fuentes y canales clasificados como disponibles, limitados o descartados.
- [ ] Candidato y fallback elegidos con razón documentada.
- [ ] Especificación del MVP aprobada.
- [ ] Marca verificada o reemplazada.

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md y docs/work/seleccion-proyecto/HANDOFF.md.
Acción manual: realiza las tres conversaciones de validación y deja notas anónimas fuera de Git.
Acción de agente: con las conclusiones agregadas, actualiza knowledge/candidatos.md y propone un ADR
de selección con una dirección recomendada y un fallback; no implementes código todavía.
Si el prompt y el handoff discrepan, manda el handoff. Confirma la acción manual antes de ejecutar.
```

## Referencias

- Plan: `PLAN.md`
- Contexto: `docs/PROJECT_CONTEXT.md`
- Roadmap: `docs/ROADMAP.md`
- Reglas: `AGENTS.md`
