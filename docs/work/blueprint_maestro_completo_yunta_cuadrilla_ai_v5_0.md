# Yunta / Cuadrilla AI — Blueprint Maestro Completo (v5.0)
## Infraestructura inteligente de coordinación laboral agrícola territorial

> **Documento de propuesta original, no vigente.** Se conserva como antecedente del equipo. El alcance
> aprobado está en [`../plans/2026-12-05-mvp-cuadrillas.md`](../plans/2026-12-05-mvp-cuadrillas.md) y la
> decisión en
> [`../decisions/0002-seleccion-coordinacion-cuadrillas.md`](../decisions/0002-seleccion-coordinacion-cuadrillas.md).
> Las afirmaciones sobre competidores, precios, compatibilidad de formatos y alcance del MVP deben
> contrastarse con [`../knowledge/competencia.md`](../knowledge/competencia.md). Los nombres de
> integrantes se reemplazaron por roles para no publicar datos personales sin consentimiento.

- **Competencia:** Hack Infra Futuro 2026 · **Track 04:** Industrias Olvidadas
- **Equipo:** Cinco integrantes del Track 4
- **Repositorio:** `MatiAlevMe/yunta`
- **Fecha:** 5 de diciembre de 2026 (19:30 hrs)
- **Nota de marca:** Cerrar un solo nombre para código, dashboard y pitch; no se valida disponibilidad de
  marca con este documento.

---

## 1. Resumen ejecutivo

**Yunta / Cuadrilla AI** es una plataforma de coordinación laboral agrícola de **ciclo cerrado** que conecta trabajadores de temporada, contratistas y productores mediante **WhatsApp, voz multilingüe (ElevenLabs), optimización matemática determinista y evidencia de fuentes oficiales (Croma)**.

No es una bolsa de empleo ni otra app que los temporeros no descargan. El sistema analiza demanda en múltiples faenas simultáneas, propone asignaciones compatibles por audio, espera aceptación explícita con **sello de tiempo (recibo de consentimiento informado)**, evita desplazamientos inútiles con aviso **"no viajes"**, diagnostica barreras de cobertura mediante un **simulador "What-If"**, recupera vacantes automáticamente ante cancelaciones y exporta la **nómina pre-validada** lista para cargar en sistemas de contratación/pago (Mi DT, MiEst, Agrak, Agroprime).

* **KPI principal:** Maximizar las **jornadas laborales efectivamente concretadas** ($\text{jornadas efectivas} / \text{jornadas requeridas}$).
* **Modelo de acceso:** **100% gratis para el trabajador siempre**; SaaS B2B para contratistas y productores.
* **Piloto inicial propuesto:** Las Cabras / Lago Rapel (Región de O'Higgins), iniciando con contratistas formalizados que ya poseen bases de trabajadores.

---

## 2. Problema y evidencia territorial

En terreno (Las Cabras / Lago Rapel), el reclutamiento de temporada sigue operando mediante filas presenciales, llamadas y grupos de WhatsApp desordenados: llegan ~100 personas para 50 cupos, la mitad pierde el pasaje y el día, mientras otro fundo cercano sufre déficit de personal.

| Antecedente | Dato citado | Interpretación rigurosa para el pitch |
| :--- | :--- | :--- |
| Demanda temporada de cerezas | ~350.000 personas (SNA, sep 2025) | Escala sectorial de demanda; no equivale al mercado pagador inmediato. |
| Superficie y peak de cosecha | 82.000 ha, diciembre–marzo (DF) | Contextualiza la ventana crítica de demanda estacional. |
| Informalidad agrícola | 40,7% (INE, jun–ago 2025) | Magnitud del desafío de formalización en el sector. |
| Desempleo en O'Higgins | 7,5% en temporada (oct–dic 2025) y 10,8% en invierno (jun–ago 2026) | Coexistencia de desempleo y demanda estacional; brecha de coordinación. |
| Observación en terreno | Convocatorias con ~100 asistentes para 50 cupos | Evidencia cualitativa territorial; base para validar en piloto. |

*(Precaución: no presentar cifras sectoriales como resultados de piloto ni prometer cobertura inexistente).*

---

## 3. Radiografía competitiva completa (Chile + Global) y tesis ganadora

El mercado actual está fracturado en tres silos que no se hablan: **optimizadores enterprise inaccesibles**, **ERPs puertas adentro** y **apps/portales que exigen formularios y CV**.

| Competidor | País | Qué hace hoy | Punto ciego donde gana Yunta / Cuadrilla AI |
| :--- | :--- | :--- | :--- |
| **MiEst** *(Amenaza alta)* | Chile | Plataforma para contratistas: gestión de cuadrillas, contratación, cumplimiento y pago de tratos; difunde ofertas por WhatsApp. | Difusión manual/unidireccional. No tiene agente conversacional por audio bidireccional, matching multifaena, control transaccional de cupos con *"no viajes"* ni diagnóstico *What-If*. |
| **AgroJob** *(Amenaza media-alta)* | Chile | App Android (marzo 2026) con registro por correo, perfil escrito, búsqueda territorial y *match* pasivo. | Exige descargar app, crear cuenta y leer/escribir formularios. No cierra cupos en tiempo real ni evita la fila de las 7 AM. |
| **FNATT + App Gysa** | Chile (O'Higgins) | Enrolamiento digital y gestión de nóminas para contratistas. | **Cobra 1 UF/año al trabajador** y obliga al contratista a subir planillas manualmente. |
| **BNE / TempChile / AgroEnlace** | Chile | Portales web de publicación y postulación (algunos exigen ClaveÚnica y CV). | 100% pasivos y basados en texto/PC; no coordinan cupos dinámicos ni transporte. |
| **Agroprime / Agrak / PickTrace / AgriSmart** | Chile / EE.UU. / Australia | Líderes de gestión laboral **puertas adentro** (asistencia biométrica/QR, cosecha por bin, pago de tratos). | Operan **después** de que el trabajador cruzó el portón. Somos su complemento aguas arriba, exportando nóminas listas para cargar. |
| **Agrik** *(Similitud muy alta)* | Australia | Verificación de visas (VEVO) con alertas a 30/14/7 días, traducción de SOPs con recibos de lectura y *reliability scores*. | App/web para *HR Managers* y *backpackers*. Sus *scores* crean riesgo de listas negras punitivas que nosotros evitamos. |
| **Yadag** | Internacional | Sistema operativo laboral con IA para equipos de RR.HH. y grandes productores. | Interfaz tradicional de RR.HH.; no opera por notas de voz en terreno para contratistas medianos/chicos. |
| **SWARM Engineering** *(Similitud algorítmica alta)* | Global / Sudamérica | Motor matemático (US$ 10M Serie A) que une pronóstico de cosecha, reclutamiento, ruteo de buses y escenarios *What-If* para mega-exportadoras. | Software *Enterprise* de cientos de miles de dólares; no interactúa con el trabajador ni recupera cancelaciones del día en tiempo real. |
| **Ganaz** | EE.UU. | Mensajería SMS traducida en 2 vías sin app, re-convocatoria de cuadrillas y exportación a *payroll*. | 100% texto SMS para oficinas de RR.HH. estadounidenses; no es voz-primero ni tiene motor prescriptivo multifaena. |

### Tesis de posicionamiento para el pitch
> *"SWARM demostró en Sudamérica que optimizar mano de obra y transporte ahorra millones, pero solo para mega-exportadoras. MiEst, Agrak y PickTrace resuelven la planilla puertas adentro. AgroJob pide bajar una app. **Nosotros democratizamos el cerebro de SWARM en el WhatsApp del contratista mediano y el audio del temporero**, cerrando la brecha entre la calle y el portón del fundo."*

---

## 4. Diferenciadores clave integrados (Ventaja 10x)

1. **Simulador "What-If" instantáneo (inspirado en SWARM):** En el dashboard, ante un déficit, el sistema explica *por qué* faltan trabajadores (ej. 3 candidatos compatibles bloqueados por falta de parada de bus en Sector Norte) y ofrece un botón **[Simular agregar parada de bus]** que recalcula la cobertura potencial al instante antes de pedir autorización humana.
2. **Recibo de Consentimiento Informado con sello de tiempo (inspirado en Agrik, sin listas negras):** Al aceptar una oferta recibida por audio en su idioma (con tarifa, horario y punto de bus), el sistema registra un *timestamp* de aceptación informada en el CSV exportable, útil para auditorías éticas (GlobalG.A.P. / SMETA) y protección contra cambios de palabra.
3. **Alertas tempranas de vencimiento documental (30/14/7 días):** Sin guardar fotos de cédulas, el sistema registra solo la fecha de vencimiento del documento habilitante y muestra *early flags* en el panel del contratista.
4. **Re-convocatoria prioritaria de "tu propia cuadrilla" (inspirado en Ganaz):** El motor abre la convocatoria primero a trabajadores que ya cumplieron o avisaron a tiempo en faenas anteriores (incentivo positivo, sin listas negras) y luego completa con la bolsa general.
5. **Escudo bidireccional con Croma:** Prevalidación documental para el trabajador (con orientación oficial citada si falta un trámite) + consulta del RUT del contratista en **Croma** (SII / DT / Poder Judicial) con estados honestos (`evidencia revisada`, `pendiente`, `requiere aclaración`, `no verificable`).
6. **Conector "Puerta Afuera → Puerta Adentro":** Botón **"Exportar Nómina Preparada (Formato Mi DT / MiEst / Agrak / Agroprime)"** en CSV.

---

## 5. Mitigación del FODA (Resumen blindado)

* **Diferenciación limitada:** Resuelta combinando 4 capas que nadie junta hoy (voz multilingüe + motor multifaena con *What-If* + Croma bidireccional + exportación a ERPs).
* **Ausencia de indicadores validados:** Tablero de KPIs en vivo + script de simulación reproducible **B0 (manual) vs. B1 (cupo simple) vs. B2 (multifaena)** claramente etiquetado como simulación.
* **Dependencia de servicios externos:** Arquitectura desacoplada con `ChannelAdapter` (WhatsApp → fallback Telegram/SMS), fallback a texto si falla TTS, y lógica de cupos 100% determinista en código propio.
* **Prevención de inasistencias:** Prioridad por aviso + check-in de bus previo a la salida + lista de espera local con reasignación dinámica.
* **Conectividad rural:** Audios de WhatsApp consumen kilobytes (operan en 3G/Edge donde una app se cae) y soportan envío asíncrono.
* **Estacionalidad:** Múltiples faenas todo el año (cosecha, poda, raleo, packing) + expansión futura a industrias temporales (construcción, logística, eventos) y contra-estación entre hemisferios.

---

## 6. Arquitectura técnica y núcleo matemático

### 6.1. Separación de responsabilidades
* **IA Generativa (LLM + ElevenLabs):** Interpreta audio/texto, extrae campos estructurados (Pydantic), repregunta si falta un dato obligatorio, traduce y genera audio natural (**Español y Portugués** validados para la demo).
* **Motor Determinista (OR-Tools / Matching + DB):** Decide factibilidad, ejecuta reservas atómicas con idempotencia, bloquea dobles compromisos y corre el diagnóstico *What-If*. **El LLM nunca asigna cupos.**
* **Evidencia Oficial (Croma):** Recupera normativa y antecedentes con fuente y fecha; nunca certifica jurídicamente de forma automática.

### 6.2. Formulación matemática e invariantes
Para un lote de planificación, con $x_{i,j} \in \{0,1\}$ (propuesta del trabajador $i$ a la faena $j$), demanda restante $D_j$, compatibilidad obligatoria $a_{i,j}$ y déficit $u_j$:

1. Maximizar cobertura: $\max \sum_{i,j} x_{i,j}$
2. Maximizar preferencias declaradas: $\max \sum_{i,j} P_{i,j} x_{i,j}$
3. Maximizar continuidad laboral: $\max \sum_{i,j} C_{i,j} x_{i,j}$
4. Minimizar desplazamiento: $\min \sum_{i,j} T_{i,j} x_{i,j}$

Sujeto a:
$$\sum_i x_{i,j} + u_j = D_j \quad \forall j$$
$$x_{i,j} \le a_{i,j}, \qquad x_{i,j} + x_{i,k} \le 1 \text{ (sin doble compromiso)}$$
$$\sum_{i,j} \text{uso\_bus}_{i,j,b} \cdot x_{i,j} \le \text{cap}_b \quad \forall b$$

**Invariantes de consistencia (cero tolerancia):**
* $\text{confirmados} + \text{reservas\_activas} \le \text{cupos\_publicados}$
* $\text{confirmaciones\_sin\_aceptacion} = 0$
* $\text{compromisos\_superpuestos} = 0$

**Máquina de estados:** `Convocado → Interesado → EnEspera / Reservado → Confirmado → Asistio / NoAsistio / Cancelado` (con expiración automática de reservas vencidas).

---

## 7. Privacidad, ética y cumplimiento legal (No negociables)

* **Art. 2 del Código del Trabajo:** Nunca se pregunta ni se filtra por nacionalidad, origen o idioma. El idioma se usa exclusivamente para comunicación, jamás para ranking.
* **Prevalidación, no certificación:** El OCR extrae datos, no certifica autenticidad; la contratación formal y verificación final siguen siendo responsabilidad del empleador.
* **Minimización de datos:** No se almacenan fotos de documentos; en la demo se usan exclusivamente datos ficticios/sintéticos.
* **Sin listas negras punitivas:** La falta de conectividad o transporte no genera bloqueos permanentes.

---

## 8. Alcance congelado del MVP (Próximas 16 horas)

### Entra al P0 (Obligatorio para la demo)
1. **Canal y Voz (`/channels`, `/voice`):** WhatsApp Sandbox (timebox estricto de 45 min → fallback Telegram) + **ElevenLabs** (Español y Portugués) + STT.
2. **Núcleo Transaccional (`/backend`):** FastAPI + PostgreSQL (o SQLite con locks), máquina de estados, bloqueo de doble compromiso, idempotencia de webhooks, sello de tiempo de aceptación, alertas de vencimiento documental y exportador **CSV (Mi DT / MiEst / Agrak / Agroprime)**.
3. **Optimización y Simulación (`/optimization`):**
   * Matching multifaena sobre **2 fundos** (Fundo A lleno, Fundo B con déficit) y 8–10 trabajadores sintéticos.
   * **Simulador What-If** para 1 barrera concreta (ej. agregar parada de bus en Sector Norte).
   * **Script B0 / B1 / B2** reproducible con resultados etiquetados como simulación.
4. **Agente y Evidencia (`/agents`):** Extracción estructurada (LLM + Pydantic) + **1 consulta real a Croma** con fuente citada y estado honesto.
5. **Dashboard (`/frontend`):** Panel en tiempo real con las 2 faenas, cupos/lista de espera, tarjeta *What-If*, alertas de vencimiento documental, botón de descarga CSV y pestaña de simulación B0/B1/B2.

### Fuera de alcance hoy (NO programar)
Firma electrónica de contratos, pagos/liquidaciones, ML de inasistencia sin datos históricos, optimización completa de flota, app móvil nativa y ranking reputacional.

---

## 9. Asignación de roles para los 5 integrantes (`MatiAlevMe/yunta`)

*Regla de Git (`AGENTS.md`): un dueño por carpeta, ramas `feat/<nombre>-<modulo>`, PRs pequeños y el rol
de Integración y calidad como responsable de `main`. (Los roles 2 al 5 pueden intercambiarse entre
ustedes según preferencia de lenguaje antes de las 20:00).*

| Integrante | Rol asignado | Carpeta(s) | Responsabilidades y entregables exactos |
| :--- | :--- | :--- | :--- |
| **1. Integración y calidad** | **Integrador + Backend Core** | `/backend` + `docs/API.md` | FastAPI, esquema de DB, máquina de estados, reservas atómicas con idempotencia, bloqueo de doble compromiso, sello de tiempo de aceptación, exportador CSV (Mi DT/Agrak), revisión/merge de PRs y deploy. |
| **2. Agentes y producto** | **Agentes, Croma & Producto** | `/agents` | Extracción estructurada de ofertas/respuestas (LLM + Pydantic), validación de campos obligatorios (repregunta), integración real con **Croma** (normativa citada + verificación de contratista con estados honestos) y alineación del flujo E2E. |
| **3. Optimización** | **Optimización & Simulación** | `/optimization` | Motor determinista multifaena (OR-Tools / flujo) para 2 fundos + 8–10 trabajadores, lógica del **Simulador What-If** (barrera de transporte/bus) y script reproducible **B0 / B1 / B2** con pruebas de invariantes. |
| **4. Voz y canales** | **Canal WhatsApp & Voz** | `/channels`, `/voice` | `ChannelAdapter` + Webhook de WhatsApp Sandbox (timebox 45 min → fallback Telegram), recepción/envío de audios y pins de bus, STT y síntesis multilingüe con **ElevenLabs** (Español + Portugués). |
| **5. Frontend y calidad** | **Frontend Dashboard, QA & Pitch** | `/frontend`, `/docs` | Dashboard en tiempo real (2 faenas, cupos/espera, tarjeta *What-If*, alertas de vencimiento documental, descarga CSV, tabla B0/B1/B2), pruebas de concurrencia/duplicados con celulares reales y guion del pitch. |

### Cronograma operativo (desde las 19:30)
* **19:30 – 20:15:** Confirmar nombre final y reparto de roles, cerrar `docs/API.md` y validar credenciales vivas (**WhatsApp Sandbox, ElevenLabs, Croma**).
* **20:15 – 02:00:** Desarrollo en paralelo en ramas separadas por cada módulo.
* **02:00 – 06:00:** Integración E2E (audio → matching 2 fundos → cancelación → reemplazo → dashboard) + pruebas de concurrencia e idempotencia.
* **06:00 – 09:00:** Conectar simulador *What-If*, tabla B0/B1/B2, alertas de vencimiento, exportador CSV y congelar código.
* **09:00 en adelante:** Estabilización, ensayo cronometrado de la demo de **90 segundos** con celulares reales y grabación de respaldo de una corrida real.

---

## 10. Guion de la demo en vivo (90 segundos)

1. **0–15 s (Problema + Mercado):** La fila de 100 personas para 50 cupos en Las Cabras mientras otro fundo tiene déficit. Contraste rápido: *"AgroJob pide bajar una app, MiEst y Agrak operan puertas adentro, SWARM cuesta cientos de miles de dólares."*
2. **15–30 s (Oferta + Croma):** El contratista publica por audio; el agente estructura la oferta y muestra la evidencia consultada en vivo con **Croma**.
3. **30–45 s (Multifaena + ElevenLabs):** Fundo A se llena (aviso *"no viajes"*), Fundo B tiene vacante; un trabajador recibe la alternativa compatible por **ElevenLabs** en su idioma y acepta (quedando registrado el sello de tiempo de consentimiento).
4. **45–60 s (Recuperación dinámica):** Alguien cancela por audio → el motor detecta el déficit, reasigna el cupo al instante y el dashboard se actualiza en vivo.
5. **60–75 s (Simulador What-If + Nómina):** Clic en **[Simular agregar parada de bus]** en Fundo B (sube cobertura), mostrar alerta de vencimiento documental y clic en **Descargar Nómina CSV (Mi DT / MiEst / Agrak)**.
6. **75–90 s (Evidencia + Cierre):** Mostrar tabla B0/B1/B2 (etiquetada como simulación) y cerrar:
   > *"Democratizamos el cerebro de optimización laboral en el WhatsApp del contratista y el audio del temporero: sin app, sin viajes perdidos y con más jornadas efectivamente trabajadas."*