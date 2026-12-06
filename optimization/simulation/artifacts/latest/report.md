# Benchmark de Impacto F15 — Simulación Discreta bajo CRN

- **Seed base:** `20261206` | **Réplicas estocásticas:** `100` | **Total corridas:** `5406`
- **Config hash:** `aa3418ddaf2e301bbf6b862db5834845dee1fa0bb5480c8158857f1c4432dc9f`
- **KPI primario:** `coverage_rate = effective_jornadas(FINISH) / required_jornadas`

## Resumen global (escenarios tuning + holdout)

| Política | Cobertura efectiva | SD | Viajes improd./corrida | Min admin/corrida | Contribución neta media (CLP) | Violaciones invariante |
|---|---:|---:|---:|---:|---:|---:|
| `B0_manual` | 38.29% | 0.170739 | 0.555556 | 70.748889 | 105994.444444 | 0 |
| `B1_digital` | 65.62% | 0.221145 | 0.288889 | 16.182667 | 181148.888889 | 0 |
| `B2_no_global` | 69.95% | 0.206408 | 0.316667 | 18.56 | 193144.444444 | 0 |
| `B2_no_recovery` | 58.26% | 0.190005 | 0.274444 | 15.433333 | 161235.555556 | 0 |
| `B2_transport` | 81.98% | 0.174472 | 0.391111 | 21.397333 | 207736.666667 | 0 |
| `B2_yunta` | 71.67% | 0.210283 | 0.324444 | 18.824 | 197905.555556 | 0 |

## Comparaciones pareadas bajo CRN (IC 95% bootstrap)

### Split `overall`

| Comparación | Δ Cobertura (pp) | Δ Rel (%) | IC 95% (frac) | Concluyente |
|---|---:|---:|---:|---|
| `B2_yunta vs B1_digital` | 6.04 pp | 9.21% | [0.051782, 0.068983] | Sí |
| `B2_yunta vs B0_manual` | 33.38 pp | 87.17% | [0.321296, 0.345116] | Sí |
| `B1_digital vs B0_manual` | 27.33 pp | 71.38% | [0.262731, 0.283773] | Sí |
| `B2_yunta vs B2_no_recovery` | 13.41 pp | 23.02% | [0.125924, 0.141899] | Sí |
| `B2_yunta vs B2_no_global` | 1.72 pp | 2.46% | [0.009976, 0.02463] | Sí |
| `B2_transport vs B2_yunta` | 10.31 pp | 14.39% | [0.093933, 0.112894] | Sí |

### Split `tuning`

| Comparación | Δ Cobertura (pp) | Δ Rel (%) | IC 95% (frac) | Concluyente |
|---|---:|---:|---:|---|
| `B2_yunta vs B1_digital` | 7.17 pp | 10.44% | [0.058958, 0.084792] | Sí |
| `B2_yunta vs B0_manual` | 35.96 pp | 90.22% | [0.341667, 0.377292] | Sí |
| `B1_digital vs B0_manual` | 28.79 pp | 72.24% | [0.271667, 0.303964] | Sí |
| `B2_yunta vs B2_no_recovery` | 12.77 pp | 20.26% | [0.116036, 0.140214] | Sí |
| `B2_yunta vs B2_no_global` | 4.04 pp | 5.63% | [0.029583, 0.051255] | Sí |
| `B2_transport vs B2_yunta` | 14.54 pp | 19.18% | [0.127917, 0.163125] | Sí |

### Split `holdout`

| Comparación | Δ Cobertura (pp) | Δ Rel (%) | IC 95% (frac) | Concluyente |
|---|---:|---:|---:|---|
| `B2_yunta vs B1_digital` | 5.15 pp | 8.14% | [0.039374, 0.062543] | Sí |
| `B2_yunta vs B0_manual` | 31.31 pp | 84.53% | [0.297874, 0.328209] | Sí |
| `B1_digital vs B0_manual` | 26.17 pp | 70.64% | [0.248373, 0.275167] | Sí |
| `B2_yunta vs B2_no_recovery` | 13.93 pp | 25.58% | [0.1285, 0.149958] | Sí |
| `B2_yunta vs B2_no_global` | -0.14 pp | -0.2% | [-0.010833, 0.007958] | No |
| `B2_transport vs B2_yunta` | 6.93 pp | 10.14% | [0.059667, 0.078792] | Sí |

## Oráculo adversarial 2x4 (`adversarial_2x4`)

- `B0_manual`: 2/4 (50.0%)
- `B1_digital`: 2/4 (50.0%)
- `B2_no_global`: 2/4 (50.0%)
- `B2_no_recovery`: 4/4 (100.0%)
- `B2_transport`: 4/4 (100.0%)
- `B2_yunta`: 4/4 (100.0%)
