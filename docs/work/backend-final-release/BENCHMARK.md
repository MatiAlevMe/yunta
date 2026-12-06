# Benchmark sintético de F05, F07 y What-If

Ejecutado en Windows 11 con Python 3.14.5. El generador produce tres perfiles por tamaño
(`balanced`, `restricted`, `dense`) con distintos niveles de disponibilidad, habilidades,
demanda, plazas de transporte y cancelación. Cada perfil usa tres réplicas y una secuencia fija
derivada de la semilla 61026. Se midieron 36 casos por revisión con presupuesto de 250 ms por
llamada al solver. El mismo presupuesto se usa para cada resolución de What-If.

```powershell
$env:PYTHONPATH = 'optimization'
uv run --no-project --python 3.14 -m optimization.benchmark_release --repeats 3 --solver-budget 0.25 --out (Join-Path $env:TEMP 'yunta-benchmark.json')
```

## Resultados tras inicializar una solución factible

| Trabajadores / faenas | F05 p50 / p95 / máx. (ms) | F07 p50 / p95 / máx. (ms) | What-If p50 / p95 / máx. (ms) | Pico Python F05, perfil denso |
|---|---:|---:|---:|---:|
| 50 / 5 | 264,8 / 265,7 / 265,7 | 42,1 / 45,8 / 45,8 | 541,5 / 544,3 / 544,3 | 0,44 MiB |
| 200 / 15 | 308,8 / 348,8 / 348,8 | 167,8 / 266,0 / 266,0 | 664,1 / 767,0 / 767,0 | 2,98 MiB |
| 500 / 30 | 401,9 / 502,6 / 502,6 | 424,8 / 670,2 / 670,2 | 921,4 / 1209,2 / 1209,2 | 7,47 MiB |
| 1000 / 50 | 561,8 / 748,5 / 748,5 | 876,4 / 1404,3 / 1404,3 | 1366,1 / 1903,7 / 1903,7 | 15,47 MiB |

F05 incluye preparación del problema y resolución. F07 suma el tiempo de decidir hasta tres
vacantes por caso, fuera de HTTP y sin latencia humana de aceptación. What-If incluye el
escenario base, la alternativa y el diagnóstico. El pico Python se mide en una réplica separada
con `tracemalloc` para excluir su costo de las latencias. Con nueve réplicas por tamaño, el p95
por rango más cercano coincide con el máximo.

| Trabajadores / faenas | Demanda mínima–máxima | F05 antes, mediana | F05 después, mín. / mediana / máx. | FIFO, mediana | Brecha máxima de cobertura antes → después | F07 con candidato | What-If con cambio de cobertura certificado |
|---|---:|---:|---:|---:|---:|---:|---:|
| 50 / 5 | 32–52 | 32 | 23 / 32 / 49 | 32 | 0 → 0 | 26/27 | 9/9 |
| 200 / 15 | 130–220 | 93 | 88 / 130 / 187 | 124 | 150 → 3 | 25/27 | 5/9 |
| 500 / 30 | 314–538 | 21 | 233 / 319 / 463 | 313 | 455 → 3 | 25/27 | 6/9 |
| 1000 / 50 | 599–1052 | 7 | 459 / 644 / 914 | 624 | 912 → 6 | 27/27 | 4/9 |

La cobertura cuenta asignaciones propuestas. La brecha resta la cota inferior de la superior de
la primera etapa. FIFO usa el mismo conjunto elegible y respeta cupos, conflictos y transporte,
priorizando la hora de respuesta sintética. Cada tamaño devolvió 9/9 planes F05 factibles y
certificó óptimo lexicográfico en 0/9. La alternativa What-If también quedó factible en los
36 casos. Con presupuesto cero todos los planes iniciales de F05 reportaron `FEASIBLE`,
`TIMEOUT` y cobertura cero con una cota válida. La verificación de restricciones arrojó
cero violaciones en las corridas de ambas revisiones.

El benchmark inicial mostró cobertura muy baja en instancias densas con tiempo limitado. El
solver ahora usa el mismo orden de sus ramas para construir una solución factible antes de
explorar. Los objetivos, restricciones, desempates y certificados usan la lógica existente.
En estrés, la mediana subió de 7 a 644 plazas, frente a 624 en el FIFO de estas instancias.
El presupuesto de 250 ms corresponde a búsqueda. La preparación y validación elevan el tiempo
de respuesta extremo. Conviene usar el estado y las cotas para decidir si se puede presentar
una recomendación como óptima. Los tiempos excluyen HTTP, SQLite, proveedores y experiencia de
campo. La formulación y los artefactos de impacto F15 conservan su versión previa.

Una segunda corrida usó el presupuesto por defecto de 2 segundos y una réplica por perfil.
Con 1000 trabajadores y 50 faenas, F05 tuvo una mediana de 2305 ms y un máximo de 2461 ms.
What-If tuvo una mediana de 4828 ms y un máximo de 5299 ms. Las 12 instancias produjeron
soluciones factibles, con cero violaciones registradas y sin certificado lexicográfico final.
El comando fue el mismo con `--repeats 1 --solver-budget 2`.
