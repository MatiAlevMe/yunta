# Yunta / Cuadrilla AI — Plan Táctico para Maximizar Puntaje (85 → 94/100)

> **Documento de trabajo, no vigente.** Las puntuaciones y proyecciones son estimaciones del documento,
> no una evaluación oficial ni evidencia de producto. Recomienda funciones que el ADR 0002 y el MVP dejan
> fuera del P0. El alcance activo está en
> [`mvp-cuadrillas`](mvp-cuadrillas/PLAN.md); no usar este plan para prometer alcance, impacto o
> funcionalidad.

**Competencia:** Hack Infra Futuro 2026 · **Track 04:** Industrias Olvidadas  
**Equipo:** Gabriel, Tomás, Álvaro, Miguel y Matías  
**Repositorio:** `MatiAlevMe/yunta` (rama `develop`)  

---

## 1. Diagnóstico de la Evaluación Actual

El diseño `v6.0` alcanza un **potencial conceptual de 85/100**, proyectando **94/100 (+9 puntos)** con una ejecución sólida y evidencia reproducible.

| Criterio de Evaluación | Peso | Puntaje Conceptual | Potencial con Ejecución | Brecha a Capturar |
| :--- | :---: | :---: | :---: | :---: |
| **Funcionalidad** | **25%** | 20 / 25 | **24 / 25** | **+4 pts** (Prioridad #1) |
| **Impacto** | **35%** | 30 / 35 | **33 / 35** | **+3 pts** (Prioridad #2) |
| **Creatividad** | **25%** | 22 / 25 | **23 / 25** | **+1 pt** |
| **Complejidad Técnica** | **15%** | 13 / 15 | **14 / 15** | **+1 pt** |
| **TOTAL** | **100%** | **85 / 100** | **94 / 100** | **+9 pts** |

### Lectura clave por componentes
* **El 78% de los puntos disponibles (+7 de +9)** dependen exclusivamente de **Funcionalidad (+4)** e **Impacto (+3)**, no de agregar nuevas ideas al diseño.
* **Joyas diferenciadoras (8.5 – 9.5/10):** *What-If conectado a ejecución operacional* (9.5), *Optimización global multifaena* (9.0), *Recuperación dinámica de vacantes* (9.0) e *IA transaccional mediante audio* (8.5). Estos 4 componentes deben ocupar el **80% del tiempo en la demo**.
* **Componentes de soporte / higiene operativa (3.0 – 6.5/10):** *Comprobante de aceptación* (6.5), *Alertas de vencimiento documental* (4.5) y *Exportación CSV* (3.0). Son necesarios para cerrar el ciclo, pero no diferencian por sí solos; deben agruparse en un solo bloque rápido al final.
* **Componentes con espacio de integración (7.5 – 8.0/10):** *Evidencia normativa mediante Croma* (7.5), *Evaluación bilateral basada en hechos* (8.0) y *Prevención de desplazamientos inútiles* (8.0).

---

## 2. Plan Táctico para Capturar los +9 Puntos

### A. Cerrar la brecha de Funcionalidad (+4 puntos: de 20 a 24/25)
El jurado penaliza demos con pantallas estáticas o promesas sin ejecución real. Acciones obligatorias:

1. **Conectar el *What-If* (9.5/10) a una ejecución real en vivo:**
   * No mostrar el *What-If* solo como un diagnóstico pasivo.
   * En el dashboard, hacer clic en **"Simular habilitar bus Zona Norte"** $\rightarrow$ el motor determinista (OR-Tools) recalcula la asignación en tiempo real, sube la cobertura (ej. de 60% a 100%) y **dispara la convocatoria por audio** a los trabajadores recién desbloqueados.
2. **Demostrar concurrencia y recuperación dinámica en vivo (9.0/10):**
   * Dos celulares responden simultáneamente al último cupo disponible: uno confirma y el otro recibe al instante el aviso **"cupos llenos, no viajes"** (8.0/10).
   * Uno de los trabajadores confirmados cancela por audio $\rightarrow$ el sistema libera la vacante, reasigna automáticamente al siguiente en lista de espera y actualiza el panel en vivo.
3. **Comprimir los componentes de 3.0 a 6.5/10 en una sola tarjeta de cierre:**
   * Dedicar máximo **5–10 segundos** de la demo a mostrar juntos el *Comprobante de aceptación (timestamp)*, las *Alertas de vencimiento documental* y el botón *Exportar Nómina CSV*.

### B. Cerrar la brecha de Impacto (+3 puntos: de 30 a 33/35)
Al no contar aún con un piloto comercial en campo ejecutado, el impacto debe sustentarse con **evidencia cuantitativa reproducible** y visibilidad territorial:

1. **Ejecutar el comparador reproducible `B0 vs B1 vs B2`:**
   * Correr el script de simulación con semillas aleatorias fijas sobre escenarios inspirados en Las Cabras (ej. exceso de candidatos, déficit localizado, cancelaciones y fallas de transporte).
   * Mostrar en el dashboard la tabla comparativa (etiquetada explícitamente como simulación) destacando el incremento en **jornadas efectivamente concretadas** y la reducción de **viajes innecesarios**.
2. **Contadores de impacto humano en tiempo real en el encabezado del Dashboard:**
   * Destacar arriba en grande 3 métricas vivas durante la demo:
     1. **Jornadas Concretadas**
     2. **Viajes Inútiles Evitados ("No viajes")**
     3. **Minutos Administrativos Ahorrados**

### C. Elevar Croma (7.5/10) y Evaluación Bilateral (8.0/10) integrándolos al flujo
En vez de mostrarlos como pestañas aisladas, incrustarlos dentro de las decisiones críticas:

1. **Croma dentro de la validación de oferta (7.5 $\rightarrow$ ~8.5/10):**
   * Al crear la oferta por audio, mostrar inmediatamente en la tarjeta de confirmación el sello de verificación del contratista y la cita normativa de Croma (ej. jornada, transporte o protección en faena) con su estado honesto (`evidencia_revisada` | `pendiente` | `no_verificable`).
2. **Evaluación bilateral dentro del mensaje de convocatoria (8.0 $\rightarrow$ ~8.5/10):**
   * Incluir el **Índice de Cumplimiento en Terreno del Contratista** (ej. *"96% de trabajadores confirma pago y horario cumplido"*) directamente en el audio/mensaje de invitación que recibe el trabajador, vinculando la confianza basada en hechos con la aceptación de la oferta.

---

## 3. Regla de Congelamiento de Alcance

* **Cero cambios adicionales al diseño:** No agregar nuevas funcionalidades ni modificar la arquitectura v6.0.
* **Foco único hasta la presentación:** Asegurar que el flujo completo (**Audio $\rightarrow$ Multifaena $\rightarrow$ "No viajes" $\rightarrow$ Cancelación/Reemplazo $\rightarrow$ *What-If* en vivo $\rightarrow$ Simulación `B0/B1/B2`**) corra sin errores y cuente con grabación de respaldo de una ejecución real.