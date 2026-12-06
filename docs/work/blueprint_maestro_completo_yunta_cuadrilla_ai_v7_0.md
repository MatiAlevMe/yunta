# Yunta / Cuadrilla AI — Blueprint Maestro Completo (v7.0)

> **Documento de propuesta, no vigente.** No modifica el
> [`ADR 0002`](../decisions/0002-seleccion-coordinacion-cuadrillas.md) ni el
> [`MVP aprobado`](../plans/2026-12-05-mvp-cuadrillas.md). Las afirmaciones sobre competidores, precios,
> Croma, nómina, verificación, financiamiento e impacto no están verificadas. Evaluación bidireccional,
> audio, *What-If*, verificación real, Croma y exportaciones quedan fuera del P0. El alcance activo está en
> [`mvp-cuadrillas`](mvp-cuadrillas/PLAN.md).

## Infraestructura inteligente de coordinación laboral agrícola territorial

**Competencia:** Hack Infra Futuro 2026 · **Track 04:** Industrias Olvidadas  
**Equipo:** Gabriel, Tomás, Álvaro, Miguel y Matías  
**Repositorio:** `MatiAlevMe/yunta` (rama `develop`)  
**Fecha:** 5 de diciembre de 2026 (21:30 hrs)  

---

## 1. Resumen ejecutivo

**Yunta / Cuadrilla AI** es una plataforma de coordinación laboral agrícola de **ciclo cerrado** que conecta trabajadores de temporada, contratistas y productores medianos mediante **WhatsApp, voz multilingüe (ElevenLabs), optimización matemática determinista, evidencia de fuentes oficiales (Croma) y confianza bilateral verificable**.

No es una bolsa de empleo ni otra app que los temporeros no descargan. El sistema opera como un filtro de calidad y coordinación operativa: prevalida habilitación laboral antes del viaje (incluyendo trabajadores interregionales y extranjeros con visa de temporada), asigna cupos compatibles entre múltiples faenas mediante voz, garantiza condiciones con **recibo de consentimiento informado**, evita desplazamientos inútiles con aviso **"no viajes"**, diagnostica barreras mediante un **simulador "What-If"**, recupera vacantes automáticamente ante cancelaciones y entrega al empleador una **Cuadrilla Verificada** con nómina lista para contratación formal (Mi DT, MiEst, Agrak, Agroprime).

* **KPI principal:** Maximizar las **jornadas laborales efectivamente concretadas** ($\text{jornadas efectivas} / \text{jornadas requeridas}$).
* **Modelo de acceso y negocio:** **100% gratis para el trabajador en Chile**; suscripción B2B por temporada para contratistas formalizados y productores medianos (con ruta de escalamiento validada hacia **CORFO / Start-Up Chile**).
* **Piloto inicial propuesto:** Las Cabras / Lago Rapel (Región de O'Higgins), expandible a corredores frutícolas de **cerezas y avellano europeo**.

---

## 2. Problema y evidencia territorial

En terreno (Las Cabras / Lago Rapel), el reclutamiento de temporada sigue operando mediante filas presenciales, llamadas y grupos de WhatsApp desordenados: llegan ~100 personas para 50 cupos, la mitad pierde el pasaje y el día, mientras otro predio cercano sufre déficit de personal. A esto se suma la movilidad de miles de trabajadores interregionales y extranjeros con visa de temporada que viajan sin certeza de empleador formal, exponiéndose a intermediarios informales o condiciones precarias.

| Antecedente | Dato citado | Interpretación rigurosa para el pitch |
| :--- | :--- | :--- |
| Demanda temporada de cerezas | ~350.000 personas (SNA, sep 2025) | Escala sectorial de demanda; no equivale al mercado pagador inmediato. |
| Superficie y peak de cosecha | 82.000 ha, diciembre–marzo (DF) | Contextualiza la ventana crítica de demanda estacional. |
| Informalidad agrícola | 40,7% (INE, jun–ago 2025) | Magnitud del desafío de formalización en el sector. |
| Desempleo en O'Higgins | 7,5% en temporada (oct–dic 2025) y 10,8% en invierno (jun–ago 2026) | Coexistencia de desempleo y demanda estacional; brecha de coordinación. |
| Observación en terreno y mentoría UDD | Filas de ~100 personas para 50 cupos + expansión de productores medianos en cerezas y avellano europeo | Evidencia territorial validada con la Dirección de Emprendimiento FEN UDD. |

*(Precaución: no presentar cifras sectoriales como resultados de piloto ni prometer cobertura inexistente).*

---

## 3. Radiografía competitiva completa (Chile + Global) y tesis ganadora

El mercado actual está fracturado en tres silos: **optimizadores enterprise inaccesibles**, **ERPs puertas adentro** y **apps/portales que exigen formularios y CV**.

| Competidor | País | Qué hace hoy | Punto ciego donde gana Yunta / Cuadrilla AI |
| :--- | :--- | :--- | :--- |
| **MiEst** *(Amenaza alta)* | Chile | Plataforma para contratistas: gestión de cuadrillas, contratación, cumplimiento y pago de tratos; difunde ofertas por WhatsApp. | Difusión manual/unidireccional. No tiene agente conversacional por audio bidireccional, matching multifaena, control transaccional de cupos con *"no viajes"* ni diagnóstico *What-If*. |
| **AgroJob** *(Amenaza media-alta)* | Chile | App Android (marzo 2026) con registro por correo, perfil escrito, búsqueda territorial y *match* pasivo. | Exige descargar app, crear cuenta y leer/escribir formularios. No cierra cupos en tiempo real ni evita la fila de las 7 AM. |
| **FNATT + App Gysa** | Chile (O'Higgins) | Enrolamiento digital y gestión de nóminas para contratistas. | **Cobra 1 UF/año al trabajador** y obliga al contratista a subir planillas manualmente. |
| **BNE / TempChile / AgroEnlace** | Chile | Portales web de publicación y postulación (algunos exigen ClaveÚnica y CV). | 100% pasivos y basados en texto/PC; no coordinan cupos dinámicos ni transporte. |
| **Agroprime / Agrak / PickTrace / AgriSmart** | Chile / EE.UU. / Australia | Líderes de gestión laboral **puertas adentro** (asistencia biométrica/QR, cosecha por bin, pago de tratos). | Operan **después** de que el trabajador cruzó el portón. Somos su complemento aguas arriba, exportando nóminas listas para cargar. |
| **Agrik** *(Similitud muy alta)* | Australia | Verificación de visas (VEVO) con alertas a 30/14/7 días, traducción de SOPs con recibos de lectura y *reliability scores*. | App/web para *HR Managers* y *backpackers*. Sus *scores* unilaterales crean riesgo de listas negras punitivas que nosotros evitamos con evaluación bilateral por hechos. |
| **Yadag** | Internacional | Sistema operativo laboral con IA para equipos de RR.HH. y grandes productores. | Interfaz tradicional de RR.HH.; no opera por notas de voz en terreno para contratistas medianos/chicos. |
| **SWARM Engineering** *(Similitud algorítmica alta)* | Global / Sudamérica | Motor matemático (US$ 10M Serie A) que une pronóstico de cosecha, reclutamiento, ruteo de buses y escenarios *What-If* para mega-exportadoras. | Software *Enterprise* de cientos de miles de dólares; no interactúa con el trabajador ni recupera cancelaciones del día en tiempo real. |
| **Ganaz** | EE.UU. | Mensajería SMS traducida en 2 vías sin app, re-convocatoria de cuadrillas y exportación a *payroll*. | 100% texto SMS para oficinas de RR.HH. estadounidenses; no es voz-primero ni tiene motor prescriptivo multifaena. |

### Tesis de posicionamiento para el pitch

> *"SWARM demostró en Sudamérica que optimizar mano de obra y transporte ahorra millones, pero solo para mega-exportadoras. MiEst, Agrak y PickTrace resuelven la planilla puertas adentro. AgroJob pide bajar una app. **Nosotros democratizamos el cerebro de SWARM en el WhatsApp del contratista mediano y el audio del temporero**, entregando cuadrillas verificadas antes de que suban al bus."*

---

## 4. Diferenciadores clave integrados (Incluyendo insights de Mentoría UDD)

1. **"Sello de Cuadrilla Verificada" (Motor de disposición a pago — insight Joaquín Lavín):**
   * Un agricultor o contratista no paga por una bolsa de empleo "al lote"; paga por la certeza de que la gente que llega es seria, está habilitada y cumple.
   * **Cómo funciona:** Yunta agrupa en un sello visible en el panel y la nómina tres señales objetivas basadas en hechos: (a) **habilitación laboral revisada** (sin guardar fotos), (b) **compromiso horario único** (bloqueo determinista de doble reserva) y (c) **historial de cumplimiento y re-convocatoria positiva** de empleadores anteriores, sin crear listas negras punitivas.
2. **Pre-arribo Interregional y Transfronterizo por Voz (insight Joaquín Lavín):**
   * Permite que temporeros que viajan desde otras regiones o desde países vecinos con visa de temporada (ej. trabajadores bolivianos de temporada) completen su perfil por audio en WhatsApp, revisen su habilitación y **confirmen su cupo con un empleador formal verificado antes de iniciar el viaje**, previniendo la informalidad, los viajes a la aventura y la explotación laboral.
3. **Evaluación Bidireccional Operativa (por Hechos y Binaria):**
   * **Trabajador $\rightarrow$ Contratista (Anónimo y agregado):** Al cierre de la faena, por audio o 1 toque en WhatsApp, responde 3 hechos verificables: (1) ¿Se cumplió la tarifa/pago acordado? (2) ¿Se respetó el horario y transporte prometido? (3) ¿Había condiciones básicas (agua/baño/sombra)? Genera un **Índice de Cumplimiento en Terreno** visible dentro del mensaje de convocatoria (ej. *"96% de trabajadores confirma pago y horario cumplido"*), complementando a **Croma**.
   * **Contratista $\rightarrow$ Trabajador (Objetivo y positivo, nunca punitivo):** Registra asistencia objetiva (`Asistió` / `Avisó a tiempo` / `No asistió`) y sello positivo opcional: **¿Lo volverías a convocar en tu cuadrilla?** Alimenta la prioridad de re-convocatoria sin bloquear ni expulsar a nadie.
4. **Simulador "What-If" conectado a ejecución real (inspirado en SWARM):**
   * Ante un déficit, el sistema explica *por qué* faltan trabajadores (ej. 3 candidatos compatibles bloqueados por falta de parada de bus en Sector Norte) y ofrece el botón **[Simular agregar parada de bus]**, recalculando cobertura y disparando las convocatorias por audio al autorizar la acción.
5. **Recibo de Consentimiento Informado con sello de tiempo (inspirado en Agrik):**
   * Al aceptar una oferta recibida por audio en su idioma (con tarifa, horario y punto de bus), el sistema registra un *timestamp* de aceptación informada en el CSV exportable, útil para auditorías éticas (GlobalG.A.P. / SMETA).
6. **Escudo bidireccional con Croma + Alertas documentales (30/14/7 días):**
   * Prevalidación documental para el trabajador (con orientación oficial citada si falta un trámite) + consulta del RUT del contratista en **Croma** con estados honestos (`evidencia_revisada`, `pendiente`, `requiere_aclaracion`, `no_verificable`) + alertas tempranas de vencimiento documental.
7. **Conector "Puerta Afuera $\rightarrow$ Puerta Adentro":**
   * Botón **"Exportar Nómina Preparada (Formato Mi DT / MiEst / Agrak / Agroprime)"** en CSV.

---

## 5. Estrategia comercial, segmento objetivo y financiamiento (Validado con UDD)

* **Clientes pagadores iniciales:**
  1. **Contratistas agrícolas formalizados** de tamaño mediano que necesitan completar cuadrillas sin perder margen por vacantes vacías, fletes perdidos o multas de 1 a 200 UTM.
  2. **Productores medianos en expansión** en cultivos intensivos en mano de obra como **cerezas y avellano europeo** (O'Higgins y Maule), que están escalando superficie plantada y requieren cuadrillas confiables sin montar departamentos internos de RR.HH.
* **Modelo de ingresos:**
  * **Trabajador en Chile:** **100% gratuito siempre** (elimina fricción de adopción y evita conflictos con normativa de intermediación laboral).
  * **Empleador / Contratista:** Suscripción B2B por temporada activa escalonada por tamaño de cuadrilla. *(Nota: a futuro, para trabajadores internacionales en origen con visa de temporada, se puede evaluar un esquema de pre-colocación financiado por el empleador o paquetes de asistencia transfronteriza).*
* **Ruta de escalamiento y financiamiento:** Validada en mentoría con Joaquín Lavín (Director Instituto de Emprendimiento FEN UDD) como caso ideal para **CORFO / Start-Up Chile** por su impacto medible en productividad agrícola, formalización laboral y trazabilidad territorial.

---

## 6. Arquitectura técnica y núcleo matemático

### 6.1. Separación de responsabilidades

* **IA Generativa (LLM + ElevenLabs):** Interpreta audio/texto, extrae campos estructurados (Pydantic), repregunta si falta un dato obligatorio, traduce y genera audio natural (**Español y Portugués** validados para la demo).
* **Motor Determinista (OR-Tools / Matching + DB):** Decide factibilidad, aplica la prioridad de **Cuadrilla Verificada**, ejecuta reservas atómicas con idempotencia, bloquea dobles compromisos y corre el diagnóstico *What-If*. **El LLM nunca asigna cupos.**
* **Evidencia Oficial (Croma):** Recupera normativa y antecedentes con fuente y fecha; nunca certifica jurídicamente de forma automática.

### 6.2. Formulación matemática e invariantes

Para un lote de planificación, con $x_{i,j} \in \{0,1\}$ (propuesta del trabajador $i$ a la faena $j$), demanda restante $D_j$, compatibilidad obligatoria $a_{i,j}$ y déficit $u_j$:

1. Maximizar cobertura: $\max \sum_{i,j} x_{i,j}$
2. Maximizar prioridad de **Cuadrilla Verificada** y preferencias declaradas: $\max \sum_{i,j} (V_{i} + P_{i,j}) x_{i,j}$
3. Maximizar continuidad laboral: $\max \sum_{i,j} C_{i,j} x_{i,j}$
4. Minimizar desplazamiento: $\min \sum_{i,j} T_{i,j} x_{i,j}$

Sujeto a:

$$
\sum_i x_{i,j} + u_j = D_j \quad \forall j
$$

$$
x_{i,j} \le a_{i,j}, \qquad x_{i,j} + x_{i,k} \le 1 \text{ (sin doble compromiso)}
$$

$$
\sum_{i,j} \text{uso\_bus}_{i,j,b} \cdot x_{i,j} \le \text{cap}_b \quad \forall b
$$

**Invariantes de consistencia (cero tolerancia):**
* $\text{confirmados} + \text{reservas\_activas} \le \text{cupos\_publicados}$
* $\text{confirmaciones\_sin\_aceptacion} = 0$
* $\text{compromisos\_superpuestos} = 0$

**Máquina de estados:** `Convocado -> Interesado -> EnEspera / Reservado -> Confirmado -> Asistio / NoAsistio / Cancelado` (con expiración automática de reservas vencidas).

---

## 7. Privacidad, ética y cumplimiento legal (No negociables)

* **Art. 2 del Código del Trabajo:** Nunca se pregunta ni se filtra por nacionalidad, origen o idioma. El idioma se usa exclusivamente para comunicación, jamás para ranking.
* **Prevalidación, no certificación:** El OCR extrae datos, no certifica autenticidad; la contratación formal y verificación final siguen siendo responsabilidad del empleador.
* **Minimización de datos:** No se almacenan fotos de documentos; en la demo se usan exclusivamente datos ficticios/sintéticos.
* **Sin listas negras punitivas:** El **Sello de Cuadrilla Verificada** se construye solo con verificación documental objetiva, puntualidad y recomendaciones positivas de re-contratación; jamás bloquea ni expulsa trabajadores.

---

## 8. Alcance congelado del MVP (Para empezar a codear ya en `develop`)

### Entra al P0 (Obligatorio para la demo — Foco en capturar 94/100)

1. **Canal y Voz (`/channels`, `/voice`):** WhatsApp Sandbox (timebox estricto de 45 min $\rightarrow$ fallback Telegram) + **ElevenLabs** (Español y Portugués) + STT.
2. **Núcleo Transaccional (`/backend`):** FastAPI + PostgreSQL (o SQLite con locks), máquina de estados, bloqueo de doble compromiso, idempotencia de webhooks, sello de tiempo de aceptación, badge `verified_crew_member` (**Cuadrilla Verificada**), endpoint `POST /api/evaluations` (evaluación bidireccional), alertas de vencimiento documental y exportador **CSV (Mi DT / MiEst / Agrak / Agroprime)**.
3. **Optimización y Simulación (`/optimization`):**
   * Matching multifaena sobre **2 fundos** (Fundo A lleno, Fundo B con déficit) y 8–10 trabajadores sintéticos (incluyendo 1 caso de **pre-arribo interregional/temporada** y prioridad positiva de Cuadrilla Verificada).
   * **Simulador What-If conectado a ejecución** para 1 barrera concreta (agregar parada de bus en Sector Norte $\rightarrow$ recalcula y dispara convocatorias).
   * **Script B0 / B1 / B2** reproducible con resultados etiquetados como simulación.
4. **Agente y Evidencia (`/agents`):** Extracción estructurada (LLM + Pydantic) + **1 consulta real a Croma** incrustada en la validación de oferta (incluyendo orientación de permiso de temporada / normativa citada) con estado honesto.
5. **Dashboard (`/frontend`):**
   * Encabezado con 3 contadores vivos: **Jornadas Concretadas**, **Viajes Inútiles Evitados ("No viajes")** y **Minutos Administrativos Ahorrados**.
   * Vista en tiempo real de las 2 faenas, cupos/lista de espera, badge **Cuadrilla Verificada**, tarjeta *What-If* interactiva, sello de cumplimiento bidireccional, tarjeta de cierre administrativo (comprobante + vencimientos + descarga CSV) y pestaña de simulación B0/B1/B2.

### Fuera de alcance hoy (NO programar)
Firma electrónica de contratos, pagos/liquidaciones, ML de inasistencia sin datos históricos, optimización completa de flota, app móvil nativa y pasarelas de cobro.

---

## 9. Asignación de roles para los 5 integrantes (`MatiAlevMe/yunta` — rama `develop`)

| Integrante | Rol asignado | Carpeta(s) | Responsabilidades y entregables exactos |
| :--- | :--- | :--- | :--- |
| **1. Tomás** | **Integrador + Backend Core** | `/backend` + `docs/API.md` | FastAPI, esquema de DB (incluyendo `evaluations` y `verified_crew_member`), máquina de estados, reservas atómicas con idempotencia, bloqueo de doble compromiso, sello de tiempo, exportador CSV, merge de PRs y deploy. |
| **2. Gabriel** | **Agentes, Croma & Producto** | `/agents` | Extracción estructurada de ofertas/respuestas/evaluaciones (LLM + Pydantic), validación de campos obligatorios, integración real con **Croma** (normativa/permiso de temporada citado + verificación de contratista con estados honestos) y alineación E2E. |
| **3. Álvaro** | **Optimización & Simulación** | `/optimization` | Motor determinista multifaena (OR-Tools / flujo) para 2 fundos + 8–10 trabajadores (incorporando prioridad de Cuadrilla Verificada y caso pre-arribo), lógica del **Simulador What-If** ejecutable y script reproducible **B0 / B1 / B2**. |
| **4. Miguel** | **Canal WhatsApp & Voz** | `/channels`, `/voice` | `ChannelAdapter` + Webhook de WhatsApp Sandbox (timebox 45 min $\rightarrow$ fallback Telegram), recepción/envío de audios (incluyendo el Índice de Cumplimiento del contratista en la convocatoria) y pins de bus, STT y síntesis con **ElevenLabs** (Español + Portugués). |
| **5. Matías** | **Frontend Dashboard, QA & Pitch** | `/frontend`, `/docs` | Dashboard en tiempo real (3 KPIs arriba, 2 faenas, badge Cuadrilla Verificada, tarjeta *What-If* interactiva, cumplimiento bidireccional, tarjeta cierre CSV, tabla B0/B1/B2), pruebas con celulares reales y guion del pitch. |

---

## 10. Guion de la demo en vivo (90 segundos)

1. **0–15 s (Problema + Validación Territorial y UDD):** La fila de 100 personas para 50 cupos en Las Cabras + el crecimiento de productores medianos en cerezas y avellano europeo. Contraste: *"AgroJob pide bajar una app, MiEst y Agrak operan puertas adentro, SWARM cuesta cientos de miles de dólares."*
2. **15–30 s (Oferta + Croma + Sello de Confianza):** El contratista publica por audio; el agente estructura la oferta, muestra la evidencia de **Croma** y el **Índice de Cumplimiento en Terreno** reportado por trabajadores anteriores.
3. **30–45 s (Multifaena + Pre-arribo + ElevenLabs):** Fundo A se llena (aviso *"no viajes"*), Fundo B tiene vacante; un trabajador (incluyendo caso pre-arribo con visa/permiso de temporada) recibe la oferta por **ElevenLabs** en su idioma y acepta con sello de tiempo, entrando con **Sello de Cuadrilla Verificada**.
4. **45–60 s (Recuperación dinámica):** Alguien cancela por audio $\rightarrow$ el motor detecta el déficit, reasigna el cupo al instante y actualiza los contadores vivos.
5. **60–75 s (What-If en vivo + Cierre Administrativo):** Clic en **[Simular agregar parada de bus]** en Fundo B (sube cobertura y dispara convocatoria) + tarjeta rápida de cierre (evaluación bidireccional + descarga CSV para Mi DT / MiEst / Agrak).
6. **75–90 s (Evidencia B0/B1/B2 + Cierre):** Mostrar tabla B0/B1/B2 (etiquetada como simulación) y cerrar:
   > *"Validamos esta tesis junto a la dirección de emprendimiento de la UDD: un productor o contratista no paga por una bolsa al lote, paga por cuadrillas verificadas que llegan a tiempo. Yunta lleva optimización laboral al WhatsApp del campo: sin app, sin viajes perdidos y con más jornadas efectivamente trabajadas."*