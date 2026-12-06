# ARRANQUE — mvp-cuadrillas

> Documento maestro de arranque y reparto. No reemplaza `PLAN.md` ni `HANDOFF.md`.
> Reúne el contexto de las conversaciones de definición, el bloqueante real, el modelo de trabajo
> paralelo, los roles, el ADR pendiente y los prompts iniciales.

**Slug:** `mvp-cuadrillas` · **Actualizado:** `2026-12-05`
**Base:** `develop` · **Rama:** una por workstream, definida en T0

## 0. Cómo usar este documento

- Se lee antes de T0 y sirve para tomar decisiones, no para registrar estado.
- El estado real sigue en `HANDOFF.md`; el alcance y las tareas, en `PLAN.md`.
- Si este documento y `HANDOFF.md` discrepan, manda `HANDOFF.md`.
- Las propuestas marcadas “a confirmar en T0” no son decisiones tomadas.
- No crea slugs, ramas ni dependencias por anticipado.

## 1. Resumen de lo conversado

- El P0 está congelado conforme al ADR 0002 y a la especificación del MVP.
- No hay código, stack, ADR de arquitectura ni roles definitivos.
- Existen dos slugs activos: `seleccion-proyecto` y `mvp-cuadrillas`.
- La propuesta de roles es: Tomás (Product Owner candidato), Matías (líder técnico y entrega), Miguel
  (canal, offline y despliegue), Álvaro (growth, pitch y métricas) y Gabriel (datos, privacidad y
  calidad).
- Ningún rol está confirmado. T0 es la primera puerta y debe dejar un acta breve en `HANDOFF.md`.
- La intención del equipo es trabajar en ramas separadas, actualizar el work slug propio y mergear a
  `develop`, sin tocar el slug de otra persona para evitar cruces.
- Hoy hay un solo slug de MVP. Si todos editan el mismo `PLAN.md` o `HANDOFF.md`, la regla anterior no
  se puede cumplir. Por eso T0 debe definir también la propiedad de archivos o sub-slugs.
- Los roles del producto son dos perfiles visuales —contratista y trabajador— más el “sistema” como
  actor que aplica reglas deterministas.
- El ADR es un registro de decisión de arquitectura. El ADR de producto ya existe (0002); el ADR de
  arquitectura y stack todavía no.
- Para escribir código se necesita ese ADR. Para empezar a trabajar en paralelo, basta T0.
- Cada rol necesita un prompt inicial; este documento los incluye.

## 2. Conceptos clave

### 2.1 Qué es un ADR

**ADR** significa *Architecture Decision Record*: un documento corto que registra una decisión
importante, sus alternativas y sus consecuencias. No es código, no es un plan y no es una
especificación de producto.

En Yunta, `docs/decisions/README.md` establece:

- archivo `NNNN-tema.md`, con números consecutivos y tema ASCII;
- contexto, alternativas, decisión y consecuencias;
- una decisión vigente se enlaza desde `PROJECT_CONTEXT.md` cuando cambia el contrato;
- no se reescribe: si cambia, se crea otro ADR que la reemplace;
- no guarda estado ni bitácora.

| Documento | Responde | Ejemplo |
|---|---|---|
| **ADR** | ¿Qué decidimos y por qué? | Base de datos, canal, persistencia, despliegue |
| **PLAN.md** | ¿Cómo organizamos el trabajo? | Tareas T0–T16, hitos M0–M4 |
| **MVP / spec** | ¿Qué debe hacer el producto? | FR-01 a FR-13, pruebas T-01 a T-11 |
| **HANDOFF.md** | ¿En qué estado está hoy? | “Sin código ni stack; T0 y ADR pendientes” |

### 2.2 Qué es un work slug

Un slug es una unidad de trabajo con alcance, responsable y rama propios. Cada slug tiene `PLAN.md`
y `HANDOFF.md`; puede haber varios activos a la vez. El slug representa un **workstream**, no una
persona. Si dos personas necesitan el mismo slug, lo dividen o coordinan antes de editar.

### 2.3 Qué es T0

T0 es la reunión de arranque. Su criterio de cierre es que cada rol tenga responsable confirmado o
vacío explícito, y que el equipo acepte el P0. No es un trámite: es la puerta que habilita el trabajo
paralelo.

## 3. El único bloqueante real

**Para empezar a trabajar en paralelo: T0.** No es solo una lista de nombres. Debe dejar cerradas
estas decisiones:

| Decisión de T0 | Por qué |
|---|---|
| Product Owner y roles | Sin dueño, las prioridades y la aceptación quedan ambiguas |
| Dedicación y suplencias | Un rol sin tiempo o sin reemplazo no es operativo |
| Workstreams y slugs | Cada rama necesita un alcance y un `HANDOFF.md` propios |
| Propiedad de archivos | Evita que dos personas editen el mismo `PLAN.md` o `HANDOFF.md` |
| Dueño y fecha del ADR | Sin ADR no se inicia código |
| Autorización de publicación | El despliegue público no se asume |

**Para escribir código: T1 (ADR de arquitectura y stack).** Es el segundo bloqueante, no el primero.
Sin ADR aprobado no se agregan dependencias ni código.

**Puede avanzar sin ADR:** T2 (prueba de canal), T10 (comparación escenificada), T12 (pitch), T15
(prototipo) y T16 (comprensión), además del diseño de T3. **No puede avanzar sin ADR:** T4–T9 y T13,
porque dependen de stack, persistencia, canal y despliegue.

### Por qué los roles solos no alcanzan

Hoy existen dos slugs, no uno por persona. Si cinco personas editan el mismo
`docs/work/mvp-cuadrillas/PLAN.md` o `HANDOFF.md`, la primera integración choca aunque cada una tenga
su rama. Por eso el bloqueante real es **T0 = roles + propiedad de archivos/slugs + regla de merge**.
Sigue siendo una sola puerta, pero debe cerrarse completa.

## 4. Modelo de trabajo paralelo

### 4.1 Reglas propuestas

1. Cada workstream nace de `develop` en una rama corta: `feat/mvp-<tema>` o `docs/mvp-<tema>`.
2. Un slug representa un workstream, no una persona. Cada slug tiene un dueño y un `HANDOFF.md` propio.
3. Nadie edita el slug de otra persona. Los cambios al slug maestro los hace su dueño.
4. `mvp-cuadrillas` es el slug de coordinación. Su dueño edita `PLAN.md`, `HANDOFF.md` y este archivo;
   los demás proponen cambios o escriben en su propio archivo o slug.
5. El merge va a `develop` con verificación. No se hace push a `main` sin autorización explícita.
6. Cada sesión actualiza el `HANDOFF.md` del slug propio, no el de los demás.
7. No se tocan `docs/plans/` ni un ADR aceptado sin autorización. Si cambia una decisión, se crea otro ADR.
8. No se commitean secretos, datos personales, audios, capturas ni respuestas crudas.

### 4.2 Opciones de estructura

| Opción | Descripción | Ventaja | Riesgo |
|---|---|---|---|
| A | Un solo slug `mvp-cuadrillas` y todos editan `PLAN.md`/`HANDOFF.md` | Máxima simplicidad | Colisiones de push y de contenido |
| B | Un slug por persona | Aislamiento total | Cinco `PLAN.md` y cinco `HANDOFF.md`; duplicación y pérdida de visión común |
| C | `mvp-cuadrillas` como coordinación + sub-slugs por workstream | Aislamiento razonable | Requiere crear y mantener varios slugs |
| D | Un slug maestro + un archivo de notas por rol | Bajo overhead y sin cruces | El estado se reparte entre archivos; requiere disciplina |

**Recomendación: opción D para empezar.** Mantener `mvp-cuadrillas` como único slug, con:

- un dueño de `PLAN.md` y `HANDOFF.md` (coordinador);
- un archivo por rol bajo `docs/work/mvp-cuadrillas/roles/` para notas de sesión y decisiones;
- una rama por persona;
- un dueño por carpeta de código, definido en el ADR.

Si un workstream crece y necesita estado propio —por ejemplo canal u offline— se promueve a un slug
independiente (opción C). No se crean cinco slugs el primer día.

## 5. Roles del equipo

### 5.1 Product Owner — Tomás (candidato propuesto)

- **Mandato:** dueño del “qué” y del “para quién”.
- **Responsabilidades:** prioridades, relación con contratistas, aceptación de historias y límites del
  pitch.
- **Entregables:** acta de T0, criterios de aceptación, decisiones de alcance y lista de vacíos.
- **Tareas:** T0, T12 y apoyo en T16.
- **Límites:** no reabre el P0; no promete tracción, piloto, precios, impacto ni verificación no
  demostrada.
- **Riesgo si falta:** decisiones lentas, retrabajo y un pitch sin dueño.

### 5.2 Líder técnico y entrega — Matías (por confirmar)

- **Mandato:** decidir y sostener la arquitectura, coordinar la implementación, la demo y el QA.
- **Responsabilidades:** ADR de stack, coordinación técnica, transacciones, panel, cancelación y
  reemplazo, suite de aceptación y demo.
- **Entregables:** ADR aprobado, implementación, pruebas T-01 a T-11 ejecutadas o limitación
  registrada, demo reproducible y video de respaldo.
- **Tareas:** T1, T4, T6, T7, T9, T11.
- **Límites:** no inicia código antes del ADR; no amplía el blueprint v5–v8; no declara impacto por una
  demo.
- **Dependencias:** con Miguel para canal, persistencia y despliegue; con Gabriel para pruebas y
  privacidad; con el PO para prioridades.

### 5.3 Canal, offline y despliegue — Miguel (por confirmar)

- **Mandato:** conectar el producto con el mundo real y con la operación.
- **Responsabilidades:** proveedor de canal, adaptador, prueba entre dos teléfonos, captura local,
  sincronización idempotente, entorno y despliegue.
- **Entregables:** evidencia técnica fechada de canal, adaptador con pruebas de duplicado y error,
  demo offline, entorno reproducible y fallback declarado.
- **Tareas:** T2, T5, T8, T13.
- **Límites:** no afirma entrega no observada; no dice “funciona offline” sin prueba; no publica sin
  autorización; no expone un reinicio destructivo.
- **Dependencias:** con Matías para arquitectura; con Gabriel para secretos y datos sintéticos; con el
  PO para el mensaje al usuario.

### 5.4 Growth, pitch y métricas — Álvaro (por confirmar)

- **Mandato:** construir la narrativa y la evidencia comunicable.
- **Responsabilidades:** comparación tradicional vs Yunta, pitch, métricas de demo y enlace con el
  lanzamiento.
- **Entregables:** comparación marcada como simulación, pitch de 1:30, métricas con fuente y fecha y
  matriz de evidencia.
- **Tareas:** T10, T12 y apoyo en T11.
- **Límites:** no presenta simulación como piloto; no usa cifras de ahorro, viajes evitados o adopción
  sin medición propia; no publica cuentas ni contenidos.
- **Dependencias:** con el PO para límites; con Gabriel para fuentes; con Matías y Miguel para lo que
  se puede mostrar en vivo.

### 5.5 Datos, privacidad y calidad — Gabriel (por confirmar)

- **Mandato:** garantizar datos sintéticos, pruebas reales, fuentes con fecha y afirmaciones honestas.
- **Responsabilidades:** fixtures, reinicio determinista, suite de aceptación, privacidad, fuentes y
  revisión de afirmaciones.
- **Entregables:** fixtures versionados, resultados T-01 a T-11, informe de límites, revisión de
  secretos y datos personales y matriz afirmación–evidencia.
- **Tareas:** T3, T9 y apoyo en T1 y T13.
- **Límites:** no acepta datos reales “para probar”; no declara una prueba pasada sin evidencia; no
  permite que una pantalla futura parezca verificación o documento legal.
- **Dependencias:** con Matías para QA; con Miguel para entorno y secretos; con Álvaro y el PO para
  afirmaciones.

## 6. Roles del producto

| Actor | Necesidad | Qué hace en el MVP | Límite |
|---|---|---|---|
| Contratista o encargado | Cubrir dos faenas sin sobrecupos ni dobles compromisos | Crea faenas, revisa estados y autoriza la convocatoria | No es un “empleador” adicional; el P0 mantiene dos roles visuales |
| Trabajador de temporada | Saber si tiene cupo antes de viajar | Recibe, acepta, rechaza o cancela por un canal real | La aceptación es operacional, no contrato ni consentimiento legal |
| Sistema | Mantener un estado consistente | Aplica reglas deterministas, expira ofertas, bloquea dobles compromisos y recupera vacantes | El LLM no asigna cupos; el estado persistido es la fuente de verdad |

**Actores secundarios no P0:** encargado de operación y organización de apoyo. Aparecen como usuarios
potenciales del problema, no como perfiles que la demo deba implementar.

## 7. El ADR pendiente

El ADR de arquitectura y stack debe decidir, como mínimo:

- lenguaje y framework;
- base de datos y persistencia;
- proveedor de canal de texto;
- mecanismo de captura local y sincronización;
- diseño del reinicio determinista de la demo;
- forma de despliegue y operación.

Debe comparar **al menos dos opciones** de canal y persistencia, considerando concurrencia, pruebas,
costo, privacidad y operación. Debe declarar consecuencias, límites y cómo se verificará. No se agrega
ninguna dependencia ni se escribe código antes de su aprobación.

## 8. Prompts iniciales

### 8.1 Prompt base

```text
Lee AGENTS.md, docs/README.md, docs/work/mvp-cuadrillas/HANDOFF.md,
docs/work/mvp-cuadrillas/PLAN.md y docs/work/mvp-cuadrillas/ARRANQUE.md.

Tu rol propuesto es <ROL>. Antes de editar, confirma ese rol, su alcance y la propiedad
de archivos en T0. Trabaja solo en la rama y el slug que T0 te asigne; no edites el slug
de otra persona. No agregues dependencias, no publiques y no toques main sin autorización.
Si el prompt y el HANDOFF discrepan, manda el HANDOFF.
```

### 8.2 Product Owner

```text
Rol: Product Owner. Responsabilidad: prioridades, relación con contratistas, aceptación
de historias y límites del pitch.

Primera acción: preparar T0 y confirmar PO, roles, dedicación, suplencias y propiedad de
archivos/slugs. Registrar un acta breve en HANDOFF.md, sin datos personales innecesarios.

No reabras el P0 del ADR 0002. No prometas tracción, piloto, precios, impacto ni
verificación no demostrada. Entrega: acta, prioridades y lista de vacíos explícitos.
```

### 8.3 Líder técnico y entrega

```text
Rol: Líder técnico y entrega. Responsabilidad: ADR de stack, coordinación de
implementación, demo y QA.

Primera acción: después de T0, escribir T1. El ADR debe comparar al menos dos opciones
de canal y persistencia, considerar concurrencia, pruebas, costo, privacidad y operación,
y declarar consecuencias, límites y verificación.

No agregues código ni dependencias antes de que el ADR esté aprobado. No amplíes el
alcance con los blueprints v5–v8. Entrega: ADR en docs/decisions/ y plan de pruebas T-01 a T-11.
```

### 8.4 Canal, offline y despliegue

```text
Rol: Canal, offline y despliegue. Responsabilidad: proveedor, adaptador, prueba entre
dos teléfonos, entorno y operación.

Primera acción: T2. Define timebox y criterio de fallo antes de probar. Registra por
separado preparado, aceptado por el proveedor, entregado y respondido. No afirmes entrega
no observada. Telegram no cumple el escenario sin datos móviles.

Después: T5, T8 y T13. No publiques el entorno sin autorización ni expongas un reinicio
destructivo. Entrega: evidencia técnica fechada, decisión de canal, fallback y despliegue reproducible.
```

### 8.5 Growth, pitch y métricas

```text
Rol: Growth, pitch y métricas. Responsabilidad: narrativa, comparación tradicional vs
Yunta, métricas y enlace con lanzamiento.

Primera acción: revisar competencia y estrategia; preparar T10 y T12. Etiqueta la
comparación como simulación, no como piloto ni medición de impacto.

No afirmes tracción, precios, ahorro, viajes evitados, jornadas adicionales ni ventajas
no auditadas. No publiques cuentas ni contenidos. Entrega: guion de comparación, pitch de
1:30 y matriz de evidencia con fuente y fecha.
```

### 8.6 Datos, privacidad y calidad

```text
Rol: Datos, privacidad y calidad. Responsabilidad: fixtures, pruebas, fuentes, privacidad
y revisión de afirmaciones.

Primera acción: T3 y T9. Crea fixtures sintéticos de un contratista, dos faenas y 8–10
trabajadores, con una incompatibilidad de transporte. Verifica el reinicio desde dos
estados sucios distintos. Completa la matriz afirmación–evidencia.

No uses datos reales, nombres, RUT, teléfonos, audios ni capturas identificables. No
declares una prueba como pasada sin evidencia registrada. Entrega: fixtures versionados,
resultados T-01 a T-11 y límites.
```

## 9. Recomendación y secuencia

### 9.1 Qué haría ahora

1. **Hacer T0 esta semana, con agenda y acta.** No hace falta una reunión larga: 60–90 minutos
   alcanzan si se decide roles, propiedad de archivos, slugs/ramas, dueño del ADR y fecha de demo.
2. **No crear cinco slugs el primer día.** Usar la opción D: un slug maestro, un archivo por rol y una
   rama por persona. Promover a slug independiente solo si un workstream lo necesita.
3. **Nombrar un solo dueño de `PLAN.md`/`HANDOFF.md`.** Los demás escriben en su archivo de rol o en su
   slug; el dueño integra. Así se evita el conflicto que preocupa al equipo.
4. **Arrancar en paralelo lo que no depende del ADR:** T2 (canal), T3 (diseño de fixtures), T10/T12
   (narrativa), T15 (prototipo) y T16 (comprensión).
5. **Poner al ADR como primera tarea técnica de Matías**, con fecha de aprobación. Sin ADR no se
   escribe código.
6. **Registrar el acta en `HANDOFF.md`** y actualizar `ARRANQUE.md` solo con las decisiones tomadas.
7. **No declarar validado nada** que no tenga evidencia: ni canal, ni mercado, ni impacto, ni piloto.

### 9.2 Orden recomendado

```text
T0 · roles + propiedad + slugs/ramas + dueño del ADR
  → T1 · ADR de arquitectura y stack
  → en paralelo: T2 canal, T3 fixtures, T10/T12 narrativa, T15/T16 prototipo
  → T4–T9 · implementación y pruebas
  → T11/T12 · demo y pitch
  → T13 · despliegue con autorización
  → cierre de `seleccion-proyecto` cuando su evidencia esté completa
```

### 9.3 Qué no recomiendo

- Empezar por el stack o por el código: contradice el ADR y el propio plan.
- Crear un slug por persona: multiplica documentación y no garantiza mejor aislamiento.
- Que todos editen el `HANDOFF.md` maestro: el conflicto es seguro.
- Presentar la demo como piloto o la comparación como impacto.
- Publicar el entorno antes de la revisión de privacidad y autorización.

## 10. Checklist del acta T0

- [ ] Product Owner confirmado y con margen de decisión explícito.
- [ ] Roles, dedicación y suplencias confirmados.
- [ ] Modelo de trabajo elegido: opción A, B, C o D.
- [ ] Workstreams, slugs y ramas definidos.
- [ ] Dueño de `PLAN.md`, `HANDOFF.md` y `ARRANQUE.md` definido.
- [ ] Archivos que cada rol puede editar y archivos prohibidos declarados.
- [ ] Dueño y fecha de aprobación del ADR de arquitectura y stack.
- [ ] Fecha, audiencia y formato de demo y pitch.
- [ ] Responsable del prototipo y de la prueba de comprensión definidos.
- [ ] Alcance de Croma aclarado y confirmado como no bloqueante.
- [ ] Quién autoriza el despliegue público y con qué revisión.
- [ ] Acta registrada en `HANDOFF.md`, sin datos personales innecesarios.

## 11. Decisiones que este documento no toma

- Roles definitivos y Product Owner.
- Stack, persistencia, canal, reinicio y despliegue.
- Estructura final de slugs y ramas.
- Fecha, audiencia y formato de demo y pitch.
- Responsable, herramienta y fidelidad del prototipo.
- Alcance exacto de Croma y revisión externa.
- Nombre comercial, cuenta pública y disponibilidad de marca.
- Futuro trabajo de lanzamiento y redes.

## 12. Referencias

- Plan y tareas: `PLAN.md`
- Estado real: `HANDOFF.md`
- Decisión de producto: `docs/decisions/0002-seleccion-coordinacion-cuadrillas.md`
- Especificación y pruebas: `docs/plans/2026-12-05-mvp-cuadrillas.md`
- Reglas del repositorio: `AGENTS.md`
- Mapa documental: `docs/README.md`
- Validación: `docs/guides/validacion-usuarios.md`
- Demo: `docs/guides/demo.md`
- Publicación segura: `docs/guides/publicacion-segura.md`
