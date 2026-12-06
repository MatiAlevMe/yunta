# HANDOFF — optimization-engine

**Slug** `optimization-engine` · **Actualizado** 2026-12-06 · **Sesión** BUILD
**Rama/base** `feat/optimization-engine` desde `develop` · **Repositorio** Yunta

## Objetivo

Entregar un motor prescriptivo aislado con óptimo verificable, diagnóstico por opción forzada y
What-If sobre datos sintéticos.

## Estado actual

- **Git** Rama creada en `9d9696f`; incorporó por merge los cuatro commits de `origin/develop` hasta
  `d02b4b5`. La reubicación documental y el ADR 0004 proceden de esos commits del equipo.
- **Documentación** PLAN reconciliado con el ADR 0004, las propuestas reubicadas y la integración fusionada.
- **Decisiones** Biblioteca estándar, política experimental `yoe-v1.0-demo`, FIFO operativo bajo ADR 0003/0004.
- **Pendiente de autorización** Etapa del producto y eventual contrato con el Core. Una convocatoria
  `OPTIMIZED_WAVES` requiere su propio ADR complementario.

### Estado por fase

| Fase | Estado | Nota |
|---|---|---|
| PLAN | Completada | Alcance experimental, matriz, tareas y propiedad documentados |
| BUILD | Verificada localmente | Motor, validador, diagnóstico y What-If sobre snapshots sintéticos |
| Integración de producto | Pendiente | Requiere autorización de etapa conforme al ADR 0004 |

## Completado en esta sesión

- `prepare(snapshot)` valida insumos, descuenta compromisos fijos, filtra alternativas declaradas
  y calcula un hash canónico. La alternativa debe traer su ocupación de turno y traslado.
- `solve(problem)` devuelve IDs de alternativas, cobertura potencial, déficit por faena abierta,
  valores por etapa, cotas de cobertura, `objective_bounds` y motivos de exclusión o término.
  `validate_plan(plan, problem)` comprueba factibilidad y consistencia del resultado.
- `opportunity_cost` calcula el costo de forzar una alternativa cuando ambas coberturas están certificadas.
  `what_if` agrega itinerarios declarados o capacidad a recursos existentes mediante una copia.
- La búsqueda acota cobertura por trabajadores, faenas y recursos. Acota el balance al repartir
  las plazas restantes y relaja cada suma por separado. Si el tiempo se agota, conserva la mejor
  solución factible y acota hasta el primer objetivo incierto. Los intervalos posteriores quedan
  pendientes hasta certificar el prefijo lexicográfico. El desempate por IDs se certifica al cerrar
  las ramas que todavía podrían mejorarlo.
- El fixture sintético F05 da 4/4 óptimo (A: W03/W04, B: W01/W02). El orden local A-first del fixture
  da 2/4. El oráculo comprobó hasta 16 alternativas. Estas cifras miden propuestas en el fixture.

## Verificación real

El endurecimiento del solver se verificó con 27 pruebas en Python 3.10 y 3.14. Incluyen un caso
de 100 alternativas con 20 plazas y 10 asientos (óptimo 10), otro de 80 alternativas con 40
trabajadores y dos faenas (20 propuestas por faena), y cortes controlados contrastados con el
óptimo exacto. Se conserva el oráculo exhaustivo de instancias pequeñas. Las corridas iniciales
del prototipo quedan registradas abajo.

| Comando o comprobación | Resultado |
|---|---|
| `python -m pytest --version`, Python 3.10.11 predeterminado | Falló con `No module named pytest` |
| `py -3.13 -m pytest optimization/tests -q`, Python 3.13.0, pytest 9.2.0 en caché | 24 pruebas y 22 subpruebas pasaron, 0,25 s |
| `& (uv python find 3.14) -m pytest optimization/tests -q`, Python 3.14.5, misma caché | 24 pruebas y 22 subpruebas pasaron, 0,26 s |
| `$env:PYTHONPATH='optimization'; python -m unittest discover -s optimization/tests -q`, Python 3.10.11 | 24 pruebas pasaron, 0,180 s |
| `python -m compileall -q optimization` | Código compiló correctamente |

Las corridas pytest usaron `PYTHONPATH` con `optimization` y las distribuciones pytest, pluggy,
iniconfig, packaging, colorama y pygments de la caché local de uv. No se instalaron paquetes.
Con pytest disponible, basta con anteponer `optimization` a `PYTHONPATH` y ejecutar
`python -m pytest optimization/tests -q` desde la raíz.

## Problemas conocidos y bloqueos

- El presupuesto de búsqueda predeterminado es de 2 s por llamada y es configurable. La búsqueda
  puede seguir siendo exponencial en el peor caso. Al agotar el presupuesto con ramas relevantes
  pendientes, devuelve `FEASIBLE` con `TIMEOUT`. What-If y costo de oportunidad calculan delta
  cuando se certifican las dos coberturas, incluso si quedan desempates pendientes.
- Cobertura de pruebas local para YOE T01–T17, sin prueba de integración del Core, medición de escala
  productiva ni simulación dinámica B0/B1/B2. El experimento T05 usa ocupación fija sintética;
  corresponde al backend gestionar el ciclo de vida real.

## Siguiente acción

`[manual: usuario]` — registrar la autorización de etapa en ADR o especificación aprobada si el equipo decide
conectar el motor al producto, y acordar el contrato con el dueño del Core.

`[agente]` — tras esa autorización, redactar la propuesta de adaptación del resultado interno al puerto del Core.

## Criterios de aceptación pendientes

- [ ] Autorización de etapa y contrato antes de una integración de producto, si se decide continuar.

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md, PLAN.md y HANDOFF.md del slug optimization-engine.
Acción manual: confirmar la autorización de etapa y coordinación con el dueño del Core.
Acción de agente: redactar la propuesta de adaptación al puerto del Core una vez autorizada.
Si el prompt y el handoff discrepan, manda el handoff. Confirma la acción manual antes de ejecutar.
```

## Referencias

- [Plan](PLAN.md)
- [ADR 0004](../../decisions/0004-alcance-ampliado-por-etapas.md)
- [YOE v1.0](../mvp-cuadrillas/features/Yunta_Optimization_Engine_Especificacion_v1.0.md)
- [Integración de backend](../mvp-cuadrillas/backend/INTEGRACION_BACKEND.md)
