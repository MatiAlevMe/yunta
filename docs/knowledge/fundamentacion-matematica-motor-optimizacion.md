# Fundamentación matemática y mejora del motor de optimización de Yunta

> **Documento técnico de referencia en Investigación Operativa (OR).** Incorporado el `2026-12-06` como insumo técnico para el **ADR de arquitectura y stack (T1)** (evaluación de CP-SAT frente a reglas deterministas puras) y el diseño de **simulación sintética (T10)**.
>
> **Alcance y límites:** este documento **no modifica el P0 congelado** del [`ADR 0002`](../decisions/0002-seleccion-coordinacion-cuadrillas.md) ni de la [`especificación del MVP`](../plans/2026-12-05-mvp-cuadrillas.md), no autoriza escribir código ni agregar dependencias antes de cerrar T0 y aprobar T1, y **toda comparativa `B0 / B1 / B2` es estrictamente simulación sobre datos sintéticos**, nunca piloto real ni ahorro auditado.

> **Nota de lectura (2026-12-15):** este documento conserva la investigación previa a la
> implementación. El ADR 0003 fijó el stack y el MVP se implementó en `develop`; las fórmulas y los
> límites se mantienen como fundamentación, no como descripción del estado actual.

## Resumen ejecutivo

El diseño de un motor determinista de optimización para Yunta (`mvp-cuadrillas`) exige resolver dos frentes en paralelo: la alineación estricta con las compuertas de gobernanza del repositorio público `MatiAlevMe/yunta` (rama `develop`) y la fundamentación matemática en Investigación Operativa (*Operations Research*, OR). La revisión de `HANDOFF.md`, `PLAN.md`, `ARRANQUE.md`, `ROLES.md`, `RECURSOS.md` y la [`especificación del MVP`](../plans/2026-12-05-mvp-cuadrillas.md) confirma una brecha crítica entre la visión de producto y el alcance congelado: el P0 está fijado en reglas deterministas auditables para 2 faenas y 8–10 trabajadores sintéticos sin código ni stack aprobado aún (bloqueado hasta cerrar T0 y aprobar el ADR T1), y deja explícitamente fuera del P0 el canal de voz/ElevenLabs, cualquier *scoring* o priorización por historial, el análisis *What-If* y el *benchmark* `B0 / B1 / B2`.

Para que este análisis sea accionable sin vulnerar el alcance congelado del proyecto, se distingue explícitamente entre lo que entra en el núcleo P0 (insumo para T1, reglas atómicas T4, recuperación T7 y comparación simulada T10) y la arquitectura objetivo **P1 / post-MVP** (*matching* global multifaena con buses zonales, equidad sin listas negras, contrafactuales *What-If* y *benchmark* `B0 / B1 / B2`). Respaldada en 12 artículos científicos revisados por pares —abarcando cosecha frutícola en Chile, transporte integrado de personal, *rerostering* dinámico, equidad en mercados laborales de dos lados y explicaciones contrafactuales en optimización lineal—, la recomendación técnica en Google OR-Tools consiste en una arquitectura híbrida: **CP-SAT** como motor operacional determinista de asignación y recuperación dinámica, complementado por una formulación **MILP/LP** (`HiGHS` / `CBC` / `GLOP`) para extracción de precios sombra y diagnóstico prescriptivo *What-If*. Debido a que la literatura revisada por pares no cuenta con un estudio empírico específico sobre despacho por WhatsApp de cuadrillas de cerezas en Chile con alertas de «no viajes», el diseño integra formalmente modelos verificados de fruticultura chilena con resultados de dominios análogos (transporte laboral, reprogramación de turnos hospitalarios y mercados *on-demand*), señalando en cada caso el alcance de la transferencia.

---

## 1. Alineación con el repositorio (`MatiAlevMe/yunta`, rama `develop`)

La revisión de gobernanza de la rama `develop` al `2026-12-05` confirma la existencia de dos bloqueantes obligatorios antes de incorporar dependencias de producto o escribir código de aplicación para el motor: ejecutar la reunión de arranque **T0** (confirmación del Product Owner y responsabilidades del equipo) y aprobar el **ADR de arquitectura y stack (T1)**, el cual debe comparar al menos dos opciones de canal de texto y persistencia en concurrencia, pruebas, costo, privacidad y operación.

Existe, además, una separación explícita entre los pilares avanzados del motor de optimización y el corte vertical congelado del P0 definido bajo el [`ADR 0002`](../decisions/0002-seleccion-coordinacion-cuadrillas.md). En la documentación vigente, los cinco pilares (`Agent / Trust / Optimizer / Recovery / Compliance`) figuran solo como mapa de visión y no como módulos aprobados. El P0 restringe el escenario a 1 contratista ficticio, 2 faenas, 8–10 trabajadores sintéticos y 1 incompatibilidad de transporte, aplicando reglas duras y operaciones atómicas exclusivamente en la capa de datos —donde el LLM tiene prohibido asignar cupos o calcular compatibilidad—. Asimismo, el repositorio prohíbe commitear datos personales reales (RUT, nombres, teléfonos, audios) o atributos protegidos (nacionalidad, género, edad, sindicación), exige revisión humana obligatoria para marcar `NO_ASISTIO` (aclarando que la falta de respuesta no equivale a inasistencia) y obliga a etiquetar toda comparativa entre coordinación tradicional y Yunta estrictamente como simulación sobre datos sintéticos, jamás como piloto real ni ahorro auditado. Tampoco figura en `RECURSOS.md` ni en la especificación del MVP una definición territorial de Las Cabras ni un protocolo previo para `B0 / B1 / B2`, por lo que dichos elementos deben incorporarse únicamente como escenario sintético de simulación (T10) o roadmap P1 sin reabrir el P0.

### Matriz de alineación por pilar técnico

| Pilar técnico | Estado en `develop` | Referencia interna | Encaje recomendado |
|---|---|---|---|
| **Compatibilidad dura y bloqueo de doble turno / sobrecupo** | Aprobado en P0 | `FR-04 · FR-05 · T4` | Implementar reglas auditables y confirmaciones atómicas en la capa de datos una vez aprobado el ADR T1. |
| **Recuperación dinámica y alerta «no viajes»** | Aprobado en P0 | `FR-07 · T7` | Liberar cupo tras cancelación, ofrecer al siguiente compatible con aceptación explícita e idempotencia y probar reinicio determinista. |
| **Stack Python + FastAPI + OR-Tools** | Pendiente de ADR | `T0 · T1` | Decisión abierta: evaluar al menos dos alternativas de canal y persistencia en T1 antes de aprobar el stack del motor. |
| **Benchmark `B0 vs B1 vs B2`** | Fuera de P0 (solo simulación T10) | `T10 · HANDOFF` | No figura como módulo del P0; escenificar comparativa tradicional vs. Yunta rotulada estrictamente como simulación sintética. |
| **Diagnóstico *What-If* y optimización de flota** | Excluido de P0 (Roadmap P1) | `HANDOFF · MVP Spec` | Mantener fuera del corte vertical P0; limitar el transporte actual a validación dura de coincidencia entre trabajador y faena. |
| **Scoring / Trust por historial** | Excluido de P0 (Requiere ADR futuro) | `HANDOFF · RECURSOS` | Sin prioridad por historial en la demo; su activación futura exige ADR, revisión de privacidad, apelación y respaldo legal. |

Desde la coordinación del equipo, esta alineación se traduce en tres reglas de ejecución inmediatas:

1. **Insumo para el ADR T1 (Líder Técnico):** la arquitectura en Google OR-Tools propuesta en la Sección 3 entra como insumo técnico del ADR T1, contrastándola frente a reglas deterministas puras en la capa de datos para las 2 faenas del P0 y justificando su valor al escalar a multifaena real.
2. **Caso particular P0 ($\gamma_w = 0$):** las invariantes del P0 (`FR-04` compatibilidad, `FR-05` confirmación atómica sin sobrecupo ni doble compromiso, `FR-06` estados operacionales y `FR-07` liberación y reemplazo idempotente) se formulan como el caso particular de la ecuación general cuando el término de reputación/equidad $\gamma_w$ se fija estrictamente en $0$.
3. **Desacoplamiento analítico (Growth/métricas y Datos/calidad):** el simulador `B0 / B1 / B2` y el diagnóstico *What-If* se aíslan en un módulo analítico desacoplado que respalde T10/T12 y T3/T9 con evidencia reproducible y sin contaminar el flujo P0 (T4–T8).

---

## 2. Tabla maestra de papers relevantes

La siguiente tabla sintetiza 12 artículos científicos revisados por pares seleccionados a través de las cinco líneas de investigación relevantes (L1 cosecha frutícola, L2 personal y transporte, L3 reprogramación dinámica y cancelaciones, L4 equidad y reputación bilateral, L5 explicaciones contrafactuales *What-If*). La selección combina investigación en cosecha frutícola desarrollada en Chile (Pontificia Universidad Católica de Chile) con artículos recientes de revistas de Investigación Operativa (*Operations Research*, *Management Science*, *European Journal of Operational Research*, *Computers and Electronics in Agriculture*, *Omega*, *International Journal of Production Economics*, *INFORMS Journal on Applied Analytics* y *ACM SIGKDD*).

| # y Línea | Referencia (Autores, Año, Revista/Conferencia y DOI) | Técnica Matemática | Aporte Concreto para Yunta |
|---|---|---|---|
| **1 · L1** Cosecha y cuadrillas | Ferrer, J.-C., Mac Cawley, A., Maturana, S., Toloza, S., & Vera, J. (2008). An optimization approach for scheduling wine grape harvest operations. *International Journal of Production Economics*, 112(2), 985–999. DOI: `10.1016/j.ijpe.2007.05.020` | Programación Lineal Entera Mixta (MILP) integrando costos operacionales, mano de obra y calidad de la fruta por ventana de cosecha | Respalda el uso de MILP en cosecha frutícola desarrollada en Chile (industria vitivinícola, transferible a cerezas de ventana crítica) para ponderar urgencia por faena $v_{wf}$ frente a planificación manual. |
| **2 · L1** Cosecha robusta | Bohle, C., Maturana, S., & Vera, J. (2010). A robust optimization approach to wine grape harvesting scheduling. *European Journal of Operational Research*, 200(1), 245–252. DOI: `10.1016/j.ejor.2008.12.003` | Optimización Robusta sobre MILP con incertidumbre en la productividad laboral efectiva durante la cosecha | Sustenta la protección del plan diario ante variabilidad de asistencia y rendimiento de cuadrillas sin exigir distribuciones probabilísticas completas en etapa temprana. |
| **3 · L1** Equidad en cosecha | Thuankaewsing, S., Khamjan, S., Piewthongngam, K., & Pathumnakul, S. (2015). Harvest scheduling algorithm to equalize supplier benefits: A case study from the Thai sugar cane industry. *Computers and Electronics in Agriculture*, 110, 42–55. DOI: `10.1016/j.compag.2014.10.005` | Optimización de programación de cosecha multi-productor con objetivo de ecualización de beneficios | Fundamenta el balanceo multifaena cuando múltiples fundos compiten por cuadrillas escasas en pico de cosecha, evitando que un solo fundo capture toda la disponibilidad. |
| **4 · L2** Personal + transporte | Tadumadze, G., Boysen, N., Emde, S., & Weidinger, F. (2019). Integrated truck and workforce scheduling to accelerate the unloading of trucks. *European Journal of Operational Research*, 278(1), 343–362. DOI: `10.1016/j.ejor.2019.04.024` | MILP indexado en tiempo, desigualdades válidas y Programación por Restricciones (CP) | Muestra que la planificación conjunta de vehículos y personal mejora sustancialmente los tiempos de flujo y puntualidad frente a asumir dotación fija, y valida CP junto a MILP para acoplamiento horario. |
| **5 · L2** Buses de empleados | Dasdemir, E., Testik, M. C., Öztürk, D. T., Şakar, C. T., Güleryüz, G., & Testik, Ö. M. (2022). A multi-objective open vehicle routing problem with overbooking: Exact and heuristic solution approaches for an employee transportation problem. *Omega*, 108, 102587. DOI: `10.1016/j.omega.2021.102587` | MILP multiobjetivo (Open VRP) y heurísticas para recogida de trabajadores con capacidad limitada de buses y *overbooking* (probado en 103 paraderos, 50 buses y 1.986 trabajadores) | Aporta la estructura de acoplamiento trabajador–paradero–bus con capacidad $Q_b$ y ofrece el contraste metodológico frente al *overbooking*, prohibido en Yunta por `FR-05`. |
| **6 · L2** Políticas de buses | Bertsimas, D., Delarue, A., Eger, W., Hanlon, J., & Martin, S. (2020). Bus Routing Optimization Helps Boston Public Schools Design Better Policies. *INFORMS Journal on Applied Analytics (Interfaces)*, 50(1), 37–49. DOI: `10.1287/inte.2019.1015` | Descomposición entera en asignación a paraderos, rutas y coordinación de horarios de inicio | Evidencia el impacto económico de optimizar buses y asignación (USD 5 millones/año de ahorro y 50 buses menos en Boston manteniendo calidad) y alerta que cambios abruptos (85% de horarios modificados) generan rechazo, validando la estabilidad como criterio en Yunta. |
| **7 · L3** Reprogramación dinámica | Maenhout, B., & Vanhoucke, M. (2018). A perturbation matheuristic for the integrated personnel shift and task re-scheduling problem. *European Journal of Operational Research*, 269(3), 806–823. DOI: `10.1016/j.ejor.2018.03.005` | Matheurística de perturbación sobre programación entera para reprogramación integrada de turnos y tareas | Sustenta el diseño del motor de recuperación dinámica (T7): reparar vacantes generadas por cancelaciones preservando la estabilidad de los trabajadores ya confirmados. |
| **8 · L3** Cancelaciones y colas | Wang, G., Zhang, H., & Zhang, J. (2024). On-Demand Ride-Matching in a Spatial Model with Abandonment and Cancellation. *Operations Research*, 72(3), 1278–1297. DOI: `10.1287/opre.2022.2399` | Teoría de colas espaciales y aproximaciones fluidas para *matching* bajo demanda con abandono y cancelación | Fundamenta el control de umbrales espaciales y ventanas de paciencia (TTL en `OFERTA_ENVIADA`) para balancear rapidez de oferta frente a cancelaciones posteriores al *matching*. |
| **9 · L3/L4** Reasignación justa | Wolbeck, L., Kliewer, N., & Marques, I. (2020). Fair shift change penalization scheme for nurse rescheduling problems. *European Journal of Operational Research*, 284(3), 1121–1135. DOI: `10.1016/j.ejor.2020.01.042` | Programación entera con esquema de penalización justa por cambios de turno en reprogramación | Permite que la recuperación dinámica multifaena reparta equitativamente los reajustes de último minuto en lugar de cargar repetidamente a los mismos trabajadores. |
| **10 · L4** Equidad en *matching* | Sühr, T., Biega, A. J., Zehlike, M., Gummadi, K. P., & Chakraborty, A. (2019). Two-Sided Fairness for Repeated Matchings in Two-Sided Markets: A Case Study of a Ride-Hailing Platform. *Proc. 25th ACM SIGKDD (KDD '19)*, 3082–3092. DOI: `10.1145/3292500.3330793` | *Matching* bipartito repetido con criterios de equidad basados en utilidades acumuladas bilaterales | Muestra cómo el *matching* orientado solo a eficiencia produce desigualdad de ingresos entre trabajadores en rondas repetidas y cómo mitigarlo ecualizando utilidades acumuladas. |
| **11 · L4** Reputación bilateral | Benson, A., Sojourner, A., & Umyarov, A. (2020). Can Reputation Discipline the Gig Economy? Experimental Evidence from an Online Labor Market. *Management Science*, 66(5), 1802–1825. DOI: `10.1287/mnsc.2019.3303` | Modelo económico de equilibrio y experimento de campo sobre reputación en mercados laborales en línea | Evidencia que la reputación del empleador disciplina el oportunismo: empleadores bien evaluados reclutan cerca de 50% más rápido que sin historial y 100% más rápido que empleadores mal evaluados, con salarios efectivos 40% mayores. |
| **12 · L5** Contrafactuales *What-If* | Kurtz, J., Birbil, Ş. İ., & den Hertog, D. (2026). Counterfactual explanations for linear optimization. *European Journal of Operational Research*, 329(1), 24–41. DOI: `10.1016/j.ejor.2025.06.016` | Explicaciones contrafactuales (débil, fuerte y relativa linealizada convexa) para optimización lineal | Respalda el diagnóstico prescriptivo *What-If*: identifica cambios mínimos en restricciones (como capacidad de buses zonales) para lograr una cobertura objetivo en tiempo del mismo orden que el problema original. |

Como respaldo complementario a estos 12 artículos principales, cuatro trabajos adicionales refuerzan piezas específicas del diseño:

- **Ahumada & Villalobos (2011)** en *Int. J. Prod. Econ.* (`10.1016/j.ijpe.2011.05.015`) muestran en productos agrícolas perecederos que la gestión dinámica basada en información supera a las prácticas tradicionales de asignación laboral fija.
- **Moz & Pato (2003, 2004)** en *Annals of Operations Research* (`10.1023/A:1022907212477`) y **Maenhout & Vanhoucke (2011, 2013)** formalizan el *rerostering* por flujos y hallan que ante disrupciones basta reoptimizar una fracción acotada (10%–30%) del plan afectado.
- **Ma, Xu & Xu (2022)** en *AAMAS* (`arXiv:2011.13908`) formalizan la equidad max-min de grupos en *matching* bipartito *online*.
- **Investigación sobre mercados laborales digitales** en *Journal of Computational Social Science* (`10.1007/s42001-020-00072-x`) documenta cómo los sistemas de reputación ingenuos generan dependencia de trayectoria y barreras de entrada (*cold-start*) que perjudican a trabajadores nuevos o vulnerables.

---

## 3. Formulación matemática recomendada para Google OR-Tools

### 3.1 Elección del solver en Google OR-Tools: arquitectura híbrida CP-SAT + MILP/LP

La estructura física del problema de Yunta acopla tres capas interdependientes: trabajadores habilitados (unos con transporte propio y otros dependientes de bus de acercamiento), una capa de transporte con buses zonales de capacidad finita —donde suele alojarse el cuello de botella real— y múltiples faenas simultáneas con cupos máximos y prohibición de doble turno, cerradas por un lazo de lista de espera que absorbe cancelaciones y emite alertas de «no viajes» al completarse el cupo. Un motor global es necesario precisamente porque debe reservar a los trabajadores con movilidad autónoma para faenas sin acercamiento y asignar los asientos del bus zonal a quienes carecen de transporte propio, decisión que una asignación secuencial por faena no puede resolver óptimamente.

A la hora de elegir el *backend* dentro de Google OR-Tools (`SimpleMinCostFlow`, `CP-SAT` o `MILP/LP` mediante `CBC` / `SCIP` / `HiGHS` / `GLOP`), cada motor presenta fronteras técnicas claras. Cuando el problema carece de horarios parcialmente superpuestos y de decisiones binarias de activación de buses, se reduce a un flujo de costo mínimo en red resoluble en fracciones de milisegundo con `SimpleMinCostFlow`, obteniendo soluciones enteras exactas por la estructura unimodular del grafo. Sin embargo, en cuanto se introducen turnos solapados entre fundos, activación discreta de buses compartidos, congelamiento de confirmaciones en recuperación dinámica y pisos de equidad, la estructura de flujo puro se rompe y el problema requiere programación entera o por restricciones.

La evidencia comparativa reciente en programación de personal indica que la Programación por Restricciones (`CP-SAT`) iguala o supera a *solvers* MILP convencionales en problemas de *scheduling* con restricciones lógicas y ventanas horarias, además de integrarse limpiamente en Python con soporte nativo para pistas (*hints*) en reoptimización. Su limitación estructural es que `CP-SAT` no entrega variables duales continuas (precios sombra $\lambda$) ni costos reducidos. En consecuencia, la recomendación para Google OR-Tools es una **arquitectura híbrida sobre un único esquema de datos**: emplear **`CP-SAT`** como motor operacional determinista (*matching* global y recuperación ante cancelaciones) y proyectar las mismas matrices de incidencia hacia **`pywraplp` (`HiGHS` / `CBC` / `GLOP`)** exclusivamente cuando se ejecute el módulo analítico de precios sombra y contrafactuales *What-If*.

#### Comparativa técnica de backends en Google OR-Tools

| Criterio técnico | `SimpleMinCostFlow` (`ortools.graph`) | `CP-SAT` (`ortools.sat`, **Motor operacional**) | `MILP / LP` (`ortools.linear_solver`: HiGHS / CBC / GLOP, **Duales / What-If**) |
|---|---|---|---|
| **1. Matching bipartito con cupos** | Óptimo (`< 1 ms`) | Óptimo (`< 10 ms`) | Óptimo (`< 20 ms`) |
| **2. Conflictos de horario superpuesto y lógica** | No soporta nativo | Óptimo (`AddAtMostOne`) | Bueno (cliques lineales) |
| **3. Activación binaria de buses zonales** | No soporta (flujo puro) | Óptimo (`BoolVar`) | Óptimo (MILP binario) |
| **4. Reoptimización ante cancelaciones** | Parcial (sin congelamiento complejo) | Óptimo (*warm-start* / *hints*) | Bueno (*re-solve*) |
| **5. Precios sombra y variables duales** | Parcial (potenciales de nodo) | No soporta nativo | Óptimo (relajación LP) |
| **6. Explicaciones contrafactuales *What-If*** | No soporta (sin modelo *What-If*) | Solo por reejecución (escenarios manuales) | Óptimo (modelo relativo lineal) |

### 3.2 Formulación matemática completa (Núcleo P0 + Extensión P1)

El modelo se plantea para una jornada de cosecha (o ventana de despacho inmediata) maximizando jornadas efectivas concretadas bajo todas las reglas operacionales del repositorio. La siguiente tabla resume los conjuntos, parámetros y variables de decisión implementables directamente en `CP-SAT` o `pywraplp`:

| Bloque | Símbolo | Definición y Alcance (P0 vs. P1) |
|---|---|---|
| **Conjuntos** | $W, F, Z, B$ | Trabajadores habilitados (sin atributos protegidos ni RUT, `FR-02`), faenas activas (2 en P0; multifaena en P1), zonas de recogida y buses disponibles ($B_f \subseteq B$ sirve a $f$; $B(w, f) \subseteq B_f$ accesible desde la zona de $w$). |
| **Conjuntos** | $\mathcal{C}, E, E^{\text{conf}}$ | Familia de cliques maximales de faenas con horarios superpuestos; arcos elegibles $E \subseteq W \times F$ prefiltrados por reglas duras auditables (`FR-04`); subconjunto $E^{\text{conf}} \subseteq E$ de asignaciones ya en estado `CONFIRMADA`. |
| **Parámetros** | $K_f, Q_b, \tau_{wf}$ | Cupo máximo publicado de faena $f$ (`FR-01`); capacidad de asientos del bus $b$; indicador binario $\tau_{wf} \in \{0, 1\}$ ($1$ si $w$ posee transporte autónomo hacia $f$, $0$ si requiere bus). |
| **Parámetros** | $v_{wf}, d_{wf}, c_{bf}^{\text{bus}}$ | Peso operacional de jornada ($1$ uniforme en P0; urgencia agronómica por ventana de madurez en P1, Ferrer et al., 2008); fricción espacial normalizada $d_{wf} \ge 0$; costo fijo de activar bus $b$ en faena $f$ ($0$ si flota ya contratada). |
| **Parámetros** | $\gamma_w, x_{wf}^0, \pi_w$ | Bono acotado de equidad/preferencia positiva (fijado en $\gamma_w = 0$ en P0 según `HANDOFF.md`); asignación previa a una cancelación $x_{wf}^0 \in \{0, 1\}$ y penalización justa por cambio $\pi_w > 0$ (Wolbeck et al., 2020). |
| **Parámetros** | $M_1, M_2, M_3, M_{\text{stab}}$ | Constantes enteras de jerarquía lexicográfica tales que $M_1 \gg M_2 \gg M_3 > 0$. |
| **Variables** | $x_{wf}, r_{wfb}, y_{bf} \in \{0, 1\}$ | Asignación de $w$ a faena $f$ (para $(w, f) \in E$); uso de asiento en bus $b \in B(w, f)$ por trabajador $w$; activación del bus $b$ hacia faena $f$ (fijo en $1$ si la ruta ya está definida). |
| **Variables** | $s_f \in \mathbb{Z}_{\ge 0}, \delta_{wf} \in \{0, 1\}$ | Vacantes sin cubrir en faena $f$ (para diagnóstico y balanceo entre fundos); variable auxiliar de perturbación en recuperación dinámica ($\delta_{wf} \ge x_{wf}^0 - x_{wf}$ y $\delta_{wf} \ge x_{wf} - x_{wf}^0$). |

#### Función objetivo

$$\max Z = \sum_{(w,f) \in E} \left( M_1 v_{wf} + M_2 \gamma_w - M_3 d_{wf} \right) x_{wf} - \sum_{b \in B} \sum_{f \in F} c_{bf}^{\text{bus}} y_{bf} - M_{\text{stab}} \sum_{(w,f) \in E} \pi_w \delta_{wf}$$

En el **P0 congelado**, esta expresión colapsa a $\max \sum_{(w,f) \in E} (M_1 - d_{wf}) x_{wf}$ (con $\gamma_w = 0$, $c_{bf}^{\text{bus}} = 0$ y $M_{\text{stab}} = 0$ en el despacho inicial), entregando una asignación puramente determinista, explicable y libre de *scoring*. En **P1**, la jerarquía lexicográfica garantiza secuencialmente: maximizar jornadas cubiertas, promover equidad y preferencia positiva sin sacrificar cobertura, reducir traslados y costos de flota, y minimizar disrupciones sobre el plan vigente ante cancelaciones.

#### Restricciones duras (*Hard Constraints*)

- **Cero sobrecupo y balance de vacantes (`FR-05`):**

$$\sum_{w:(w,f) \in E} x_{wf} + s_f = K_f \qquad \forall f \in F$$

- **Prohibición estricta de doble turno superpuesto (`FR-05`):**

$$\sum_{f \in C:(w,f) \in E} x_{wf} \le 1 \qquad \forall w \in W, \; \forall C \in \mathcal{C}$$

- **Factibilidad de transporte por trabajador (`FR-04`):** todo trabajador asignado sin transporte autónomo debe contar exactamente con un asiento de bus garantizado:

$$x_{wf} \le \tau_{wf} + \sum_{b \in B(w,f)} r_{wfb}, \qquad \sum_{b \in B(w,f)} r_{wfb} \le x_{wf} \qquad \forall (w,f) \in E$$

- **Capacidad finita del bus zonal y unicidad de destino por turno:**

$$\sum_{w:(w,f) \in E, \, b \in B(w,f)} r_{wfb} \le Q_b y_{bf} \qquad \forall b \in B, \; \forall f \in F; \qquad \sum_{f \in F} y_{bf} \le 1 \qquad \forall b \in B$$

- **Protección de confirmaciones vigentes en recuperación dinámica:**

$$x_{wf} = 1 \qquad \forall (w,f) \in E^{\text{conf}}$$

#### Restricciones blandas (*Soft Constraints*, activables en P1)

Bajo escasez aguda de cuadrillas en temporada alta, conviene añadir dos holguras penalizadas en $Z$:

1. **Cota de equidad entre faenas** (inspirada en Thuankaewsing et al., 2015): minimiza la tasa máxima de vacancia $\eta \ge s_f / K_f$ mediante un término $-\lambda_{\text{eq}} \eta$, evitando que un fundo absorba el 100% de la oferta mientras otro queda paralizado.
2. **Piso de inclusión *cold-start*:** reserva una cuota mínima de ofertas a trabajadores nuevos elegibles cuando existan candidatos funcionalmente equivalentes, evitando que el algoritmo concentre jornadas solo en trabajadores con historial previo.

### 3.3 Equidad y reputación positiva sin listas negras ni penalización *cold-start* (Post-P0)

El repositorio excluye categóricamente cualquier *scoring* o prioridad por historial en el P0 y exige un ADR futuro con fuentes de datos, mecanismo de apelación y revisión legal antes de activar un pilar de confianza (*Trust*). Para esa etapa posterior, la literatura en equidad de *matching* repetido y economía de plataformas permite diseñar un término $\gamma_w$ matemáticamente seguro que recompensa cumplimiento verificado sin crear listas negras punitivas ni barreras *cold-start*.

Dado que `NO_ASISTIO` exige revisión humana y la falta de respuesta nunca equivale a falta, el cumplimiento objetivo se modela con un suavizado bayesiano neutral (*prior Beta*) acoplado a un bono truncado estrictamente no negativo:

$$\hat{\rho}_w = \frac{\alpha_0 + A_w}{\alpha_0 + \beta_0 + N_w}, \qquad \gamma_w = \omega_1 \max\left(0, \, \hat{\rho}_w - \rho_0\right) + \omega_2 \mathbb{I}\left[\text{recontratación positiva}_{wf}\right] + \omega_3 \phi_w^{\text{eq}}$$

donde:

- $A_w$ cuenta jornadas efectivamente asistidas (`ASISTIO`),
- $N_w$ cuenta jornadas confirmadas y auditadas,
- $\rho_0 = \frac{\alpha_0}{\alpha_0 + \beta_0}$ es el valor base neutro asignado a todo trabajador nuevo ($N_w = 0$), y
- $\phi_w^{\text{eq}} = \max(0, \bar{u} - u_w)$ captura la equidad acumulada inspirada en el enfoque de utilidades acumuladas de Sühr et al. (2019), comparando los turnos acumulados $u_w$ del trabajador contra el promedio semanal $\bar{u}$.

Esta formulación ofrece tres propiedades auditables:

1. Un trabajador nuevo ($N_w = 0$) parte exactamente en el nivel neutro $\hat{\rho}_w = \rho_0$ y recibe un impulso positivo $\omega_3 \phi_w^{\text{eq}} > 0$ al acumular menos turnos que la media, contrarrestando el efecto de trayectoria documentado en mercados laborales digitales.
2. La función $\max(0, \hat{\rho}_w - \rho_0)$ impide puntajes negativos y elimina la posibilidad técnica de listas negras algorítmicas.
3. Como Sühr et al. (2019) utilizan métodos empíricos sin acotar la caída de eficiencia global, en Yunta el término $\gamma_w$ se mantiene estrictamente subordinado a $M_1 v_{wf}$ para operar solo como desempate explicable sin sacrificar cobertura. Además, en coherencia con el hallazgo experimental de Benson, Sojourner & Umyarov (2020) —donde empleadores bien evaluados reclutan alrededor de 50% más rápido que aquellos sin historial y 100% más rápido que malos empleadores—, la fase P1 debería incluir métricas objetivas bilaterales sobre contratistas y fundos (puntualidad de pago y cumplimiento del transporte prometido).

### 3.4 Implementabilidad práctica en Python (Post-ADR T1)

Una vez cerradas las compuertas T0 y T1, esta formulación entera es compacta y, como estimación de ingeniería para el tamaño de instancia de Yunta, implementable en Python sobre `ortools.sat.python.cp_model` como módulo puro desacoplado de FastAPI y de la capa de persistencia. Para cumplir la exigencia de reinicio determinista y trazabilidad (`HANDOFF.md`, `ROLES.md`, T9), el *solver* debe fijar un único hilo de búsqueda (`num_search_workers = 1`) o un ordenamiento canónico de variables con desempate determinista por identificador y orden de disponibilidad, ejecutando toda confirmación (`OFERTA_ENVIADA -> CONFIRMADA`) dentro de una transacción atómica ACID con bloqueo de fila sobre el cupo de la faena para asegurar cero sobrecupo ante mensajes concurrentes.

---

## 4. Diseño matemático de recuperación dinámica, *What-If* y *benchmark* (`B0 / B1 / B2`)

### 4.1 Algoritmo de recuperación dinámica ante cancelaciones (`FR-06` y `FR-07`)

En la literatura de programación de citas médicas y transporte corporativo (por ejemplo, Zacharias & Pinedo, 2014; Dasdemir et al., 2022), el *no-show* suele amortiguarse mediante *overbooking* físico. En el contexto agrícola de Yunta, el sobrecupo está prohibido (`FR-05`) porque movilizar a un temporero de madrugada hacia un fundo para devolverlo sin trabajo genera un perjuicio económico directo y quiebra la adopción del sistema. La alternativa coherente con `PLAN.md` y `FR-07` es sustituir el sobrecupo físico por una cola activa de reserva (`EN_ESPERA`) sin desplazamiento previo, acoplada a reasignación inmediata y alertas automáticas de «cupos llenos, no viajes».

Apoyado en la literatura de *rerostering* localizado —donde Maenhout & Vanhoucke (2011, 2013, 2018) muestran que reparar contingencias reoptimizando solo el subconjunto afectado (típicamente 10%–30% del plan) preserva calidad y estabilidad—, el esquema justo de penalización de cambios de Wolbeck et al. (2020), y la modelación de paciencia y cancelaciones de Wang, Zhang & Zhang (2024), el algoritmo determinista de recuperación ante un evento de cancelación en $(f^*, b^*)$ opera en cinco pasos:

1. **Liberación atómica e idempotente:** registrar la transición `CONFIRMADA -> CANCELADA` validando un identificador único de evento (descartando webhooks duplicados), incrementar en $+1$ los cupos disponibles de la faena $f^*$ y liberar $+1$ asiento en el bus $b^*$ si el trabajador cancelado requería transporte compartido.
2. **Construcción del subproblema local:** fijar $x_{wf} = 1$ para todo par en `CONFIRMADA` (invariante de estabilidad) y restringir el universo de candidatos a trabajadores en `EN_ESPERA` compatibles con $(f^*, b^*)$ sin conflicto horario en $\mathcal{C}$ ni otra oferta pendiente.
3. **Selección del siguiente candidato compatible:** en el P0 (2 faenas sin *scoring*), seleccionar de forma determinista el siguiente candidato según prioridad explícita y auditable (orden de disponibilidad y compatibilidad de transporte). En P1 (multifaena), resolver `CP-SAT` sobre el subproblema local maximizando $\Delta Z$ —permitiendo reacomodos óptimos si un candidato en espera con transporte propio desbloquea un asiento de bus para otro trabajador— ponderando cualquier cambio voluntario con $\pi_w$.
4. **Emisión de oferta con TTL calibrado:** transicionar al candidato a `OFERTA_ENVIADA` con una ventana de expiración decreciente a medida que se aproxima la salida del bus. Por analogía con evidencia empírica en programación de citas ambulatorias —donde acortar el horizonte de reserva redujo cancelaciones y *no-shows* de último minuto en 8.07%–15.70% relativo y tiempos de espera más largos elevaron la tasa de inasistencia—, reducir la ventana de incertidumbre mejora la tasa de cumplimiento. El reemplazo jamás se autoconfirma: exige aceptación explícita (`OFERTA_ENVIADA -> CONFIRMADA`); si expira el TTL, pasa a `EXPIRADA` y el ciclo regresa al paso 3.
5. **Cierre de cupos y alerta «cupos llenos, no viajes»:** en el instante en que la confirmación atómica completa $\sum_w x_{wf^*} = K_{f^*}$, el adaptador de canal despacha la notificación de cierre y estado de «no viaje» a todos los trabajadores remanentes en `EN_ESPERA` o con oferta competida, evitando desplazamientos inútiles.

#### Máquina de estados operacional auditable (`FR-06 · FR-07`)

```text
                      ┌──────────────────────────────────────────────────┐
                      ▼                                                  │
[EN_ESPERA] ──(selección determinista)──► [OFERTA_ENVIADA] ──(declina)──► [RECHAZADA]
   ▲                                          │       │
   │                                (vence TTL)       │ (aceptación explícita atómica)
   │                                          ▼       ▼
   │                                     [EXPIRADA]  [CONFIRMADA] ──(cupo lleno)──► Alerta «Cupos llenos, no viajes»
   │                                                  │     │   │
   │                  (libera cupo + recuperación) ◄──┘     │   └──(sync offline idempotente)──► [ASISTIO]
   │                                  ▼                     │
   └──────────────────────────── [CANCELADA]                └──(revisión humana obligatoria)──► [NO_ASISTIO]
```

> Reglas invariantes de estado: falta de respuesta nunca equivale a `NO_ASISTIO`; la recuperación desde `CANCELADA` o `EXPIRADA` jamás autoconfirma un reemplazo.

### 4.2 Diagnóstico prescriptivo *What-If* y detección de cuellos de botella (Post-P0)

En Programación Lineal clásica, toda restricción con holgura cero limita directamente el óptimo (*binding constraint*) y su precio sombra o variable dual $\lambda$ mide la mejora marginal de relajar esa barrera. No obstante, la literatura reciente en optimización explicable (*XOpt*) y explicaciones contrafactuales advierte dos limitaciones relevantes para usuarios de terreno: los precios sombra son estrictamente locales —en cuanto otra restricción se vuelve activa, el precio sombra sobreestima la ganancia real— y resultan opacos frente a preguntas operacionales concretas del contratista («¿cuántas jornadas adicionales cubro si agrego un bus de 15 asientos en esta zona?»).

Para superar ambas limitaciones en **P1**, se recomienda un módulo prescriptivo en dos etapas:

1. **Etapa 1 — Filtrado rápido de restricciones candidatas (Relajación LP):** resolver la relajación continua del modelo de la Sección 3 en `GLOP` o `HiGHS` (OR-Tools) y seleccionar toda restricción de capacidad de bus $b \in B$ con holgura cero y dual $\lambda_b > 0$, junto con cualquier zona $z \in Z$ que combine trabajadores elegibles sin transporte propio no asignados y vacantes abiertas $s_f > 0$ en faenas compatibles.
2. **Etapa 2 — Contrafactual exacto (Kurtz, Birbil & den Hertog, 2026):** sobre las restricciones candidatas, resolver el problema de explicación contrafactual relativa linealizada —que encuentra el cambio mínimo en capacidades de bus ($\Delta Q_b$ o activación de un bus candidato $y_{b_{\text{nuevo}}, f} = 1$) requerido para alcanzar una meta de cobertura, con tiempos de cómputo del mismo orden que el problema original— y certificar el impacto entero exacto reresolviendo `CP-SAT`:

$$\Delta\text{Cobertura}(b_{\text{nuevo}}) = \sum_{(w,f) \in E'} x_{wf}^*(\text{con bus}) - \sum_{(w,f) \in E} x_{wf}^*(\text{base})$$

Esta salida se traduce a una prescripción comprensible y auditable para el contratista (por ejemplo: identificar que un bloque específico de trabajadores habilitados quedó fuera por ausencia de acercamiento mientras una faena cerró con vacantes, cuantificando exactamente cuántas jornadas extra se desbloquean al habilitar un bus).

### 4.3 *Benchmark* reproducible (`B0 vs. B1 vs. B2`) y métricas estándar de OR

> **Etiquetado obligatorio:** conforme a `HANDOFF.md` y `ROLES.md`, toda comparación entre `B0`, `B1` y `B2` debe presentarse estrictamente como **simulación sobre datos sintéticos**, con semillas fijas y múltiples réplicas Monte Carlo (variando tasas de cancelación de último minuto, disponibilidad de buses zonales y proporción de trabajadores con movilidad propia), sin atribuirse resultados de pilotos reales.

Las tres políticas evaluadas sobre exactamente los mismos conjuntos de demanda y eventos estocásticos de cancelación son:

| Dimensión | `B0` — Manual descentralizada (Línea base) | `B1` — Local / *Greedy* secuencial | `B2` — Yunta global + recuperación |
|---|---|---|---|
| **Alcance de decisión** | WhatsApp y llamadas por fundo sin visibilidad cruzada ni control atómico | Reglas duras `FR-04` / `FR-05` por faena en orden secuencial, sin optimización global | `CP-SAT` multifaena simultáneo con bloqueo estricto de doble turno |
| **Manejo de transporte** | Sin coordinación de buses ni validación zonal de acceso | Miope: asigna trabajadores con transporte propio a faenas que ya tienen bus, dejando sin cobertura faenas sin bus | Asignación coordinada de buses zonales y reserva de movilidad autónoma para faenas sin acercamiento |
| **Recuperación ante cancelación** | Manual y tardía; permite colisiones y sobrecupos | Reasignación miope por faena aislada ante vacantes | Recuperación localizada inmediata desde `EN_ESPERA` (`FR-07`) con aceptación explícita |
| **Riesgo de viaje inútil** | Alto (sobrecupos y desplazamientos sin cupo garantizado) | Moderado (suboptimalidad clásica ante cruces multifaena) | Mitigado (bloqueo atómico + alerta automática «Cupos llenos, no viajes») |

#### Las 7 métricas estándar de Operations Research (`B0 / B1 / B2`)

Reportar con media e intervalo de confianza al 95% entre réplicas sintéticas:

| Métrica Estándar de OR | Definición Matemática | Qué Valida ante el Jurado Técnico |
|---|---|---|
| **1. Fill Rate Efectivo (Cobertura)** | $$\frac{\sum_{w,f} \mathbb{I}[\text{ASISTIO}_{wf}]}{\sum_{f \in F} K_f}$$ | Cuantifica la ganancia en jornadas efectivamente concretadas en campo bajo idéntica oferta laboral. |
| **2. Wasted Travel Rate (Viajes inútiles)** | $$\frac{\text{Trabajadores desplazados sin cupo efectivo}}{\text{Total de desplazamientos realizados}}$$ | Mide la eliminación de traslados rurales sin paga gracias al bloqueo atómico y la alerta «no viajes». |
| **3. Tasa de Violación de Invariantes** | $$\frac{\text{Sobrecupos} + \text{Dobles compromisos}}{\text{Total de confirmaciones}}$$ | Audita el cumplimiento estricto de `FR-05` ($0.0\%$ garantizado por construcción en `B1` y `B2` frente a colisiones en `B0`). |
| **4. Vacancy Recovery Rate y Time-to-Fill** | $$\frac{\text{Vacantes recuperadas antes de salida}}{\text{Total de cancelaciones}}$$ y mediana de minutos hasta reconfirmación | Mide la resiliencia operativa frente a cancelaciones de último minuto (`FR-07` / T7). |
| **5. Equidad Rawlsiana e Inclusión *Cold-Start*** | $\min_g \text{Tasa de asignación}_g$ (o índice de Gini de turnos) y ratio $$\frac{\text{Colocación nuevos}}{\text{Colocación recurrentes}}$$ | Verifica ausencia de sesgo y mitigación del problema *cold-start* (Sühr et al., 2019; Ma et al., 2022). |
| **6. Schedule Perturbation Rate (Estabilidad)** | $$\frac{\sum_{w,f} \delta_{wf}}{\sum_{w,f} x_{wf}^0}$$ | Controla el grado de alteración del plan al recuperar vacantes ($0\%$ sobre confirmados bajo congelamiento; Maenhout & Vanhoucke, 2018). |
| **7. Latencia y Determinismo** | Percentil 95 de tiempo de resolución de `CP-SAT` (ms) y hash idéntico en $k$ ejecuciones repetidas | Valida operación en tiempo real por mensajería y reinicio determinista auditable (`HANDOFF.md`). |

---

## 5. Argumentos y citas listas para el pitch técnico

Conforme a las reglas de integridad del repositorio, estas afirmaciones se presentan como **respaldo científico de diseño y marco de simulación** —nunca como ahorros o resultados ya auditados en un piloto real de Yunta—:

1. **Respaldo en cosecha frutícola chilena y agricultura perecedera:** «La programación manual subutiliza cuadrillas en ventanas críticas de cosecha. Modelos MILP y de optimización robusta desarrollados en Chile para la industria vitivinícola (Ferrer et al., 2008, *IJPE*; Bohle, Maturana & Vera, 2010, *EJOR*) y estudios en productos perecederos (Ahumada & Villalobos, 2011, *IJPE*) muestran que la asignación dinámica basada en información supera consistentemente a la planificación laboral fija tradicional cuando existe incertidumbre operativa.»
2. **Superioridad del acoplamiento transporte–cuadrillas frente a asignaciones locales (*greedy*):** «Coordinar cada faena por separado desperdicia trabajadores con transporte propio en fundos que ya tienen bus. La literatura en programación integrada de personal y transporte (Tadumadze et al., 2019, *EJOR*; Dasdemir et al., 2022, *Omega*; Bertsimas et al., 2020, *INFORMS Interfaces* —donde optimizar rutas y asignación de buses en Boston generó USD 5 millones anuales de ahorro con 50 buses menos manteniendo el servicio—) muestra que resolver transporte y asignación de manera conjunta destraba capacidad que los métodos locales no ven.»
3. **Recuperación dinámica con lista de espera en lugar de sobrecupo físico:** «En lugar de recurrir al *overbooking* físico que hace viajar en vano a temporeros rurales, Yunta aplica principios de reprogramación localizada ante ausencias (Maenhout & Vanhoucke, 2018, *EJOR*; Wolbeck et al., 2020, *EJOR*) y control de ventanas de paciencia frente a cancelaciones (Wang, Zhang & Zhang, 2024, *Operations Research*), promoviendo reemplazos desde lista de espera con aceptación explícita y alertas deterministas de "no viajes".»
4. **Equidad sin listas negras ni penalización *cold-start*:** «A diferencia de plataformas cuyos rankings punitivos amplifican desigualdades, nuestro diseño futuro incorpora equidad acumulada en *matching* repetido (Sühr et al., 2019, *ACM KDD*) y reputación objetiva bilateral —que según evidencia experimental en mercados laborales digitales (Benson, Sojourner & Umyarov, 2020, *Management Science*) permite a empleadores confiables reclutar cerca de 50% más rápido que aquellos sin historial y el doble de rápido que malos empleadores—.»
5. **Explicabilidad prescriptiva (*What-If*) sobre un motor auditable:** «Nuestro motor no es una caja negra: combinando dualidad lineal con explicaciones contrafactuales relativas —resolubles en el mismo orden de tiempo que el modelo lineal original (Kurtz, Birbil & den Hertog, 2026, *EJOR*)—, Yunta podrá cuantificar con exactitud qué cuello de botella logístico, como habilitar un bus zonal, desbloquea mayor cobertura efectiva de cosecha.»

---

## 6. Referencias y fuentes

### Documentos internos del repositorio (consultados `2026-12-05` / `2026-12-06`)

- Decisión de producto: [`../decisions/0002-seleccion-coordinacion-cuadrillas.md`](../decisions/0002-seleccion-coordinacion-cuadrillas.md)
- Especificación del MVP: [`../plans/2026-12-05-mvp-cuadrillas.md`](../plans/2026-12-05-mvp-cuadrillas.md)
- Flujo de coordinación y límites: [`coordinacion-cuadrillas.md`](coordinacion-cuadrillas.md)
- Documentos de trabajo del slug activo `mvp-cuadrillas` (`HANDOFF.md`, `PLAN.md`, `ARRANQUE.md`, `ROLES.md`, `RECURSOS.md`)

### Referencias académicas y técnicas externas (consultadas `2026-12-06`)

- **12 artículos principales:** Ferrer et al. (2008) DOI `10.1016/j.ijpe.2007.05.020`; Bohle, Maturana & Vera (2010) DOI `10.1016/j.ejor.2008.12.003`; Thuankaewsing et al. (2015) DOI `10.1016/j.compag.2014.10.005`; Tadumadze et al. (2019) DOI `10.1016/j.ejor.2019.04.024`; Dasdemir et al. (2022) DOI `10.1016/j.omega.2021.102587`; Bertsimas et al. (2020) DOI `10.1287/inte.2019.1015`; Maenhout & Vanhoucke (2018) DOI `10.1016/j.ejor.2018.03.005`; Wang, Zhang & Zhang (2024) DOI `10.1287/opre.2022.2399`; Wolbeck, Kliewer & Marques (2020) DOI `10.1016/j.ejor.2020.01.042`; Sühr et al. (2019) DOI `10.1145/3292500.3330793`; Benson, Sojourner & Umyarov (2020) DOI `10.1287/mnsc.2019.3303`; Kurtz, Birbil & den Hertog (2026) DOI `10.1016/j.ejor.2025.06.016`.
- **4 artículos complementarios:** Ahumada & Villalobos (2011) DOI `10.1016/j.ijpe.2011.05.015`; Moz & Pato (2004) DOI `10.1023/A:1022907212477`; Ma, Xu & Xu (2022) `https://arxiv.org/abs/2011.13908`; mercados laborales digitales y *cold-start* DOI `10.1007/s42001-020-00072-x`.
- **Solvers, programación de citas y optimización explicable:** Google OR-Tools (*Employee Scheduling*, *Assignment as Min Cost Flow*, *Minimum Cost Flows*), `https://developers.google.com/optimization/scheduling/employee_scheduling`; Wallace (*Hybrid Algorithms in Constraint Programming*), `https://www.researchgate.net/publication/221090959_Hybrid_Algorithms_in_Constraint_Programming`; Zacharias & Pinedo (2014, *Appointment Scheduling with No-Shows and Overbooking*); *Explainable Optimization* (`https://arxiv.org/html/2606.08675v2`); CE4LOPT (`https://github.com/JannisKu/CE4LOPT`).
