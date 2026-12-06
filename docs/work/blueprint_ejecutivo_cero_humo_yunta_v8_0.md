# Yunta — Blueprint Ejecutivo "Cero Humo" (v8.0)

> **Documento de propuesta, no vigente.** No modifica el
> [`ADR 0002`](../decisions/0002-seleccion-coordinacion-cuadrillas.md) ni el
> [`MVP aprobado`](../plans/2026-12-05-mvp-cuadrillas.md). Las afirmaciones sobre impacto, validación,
> competidores, Croma, nómina, verificación, financiamiento y pila técnica no están verificadas. Se
> rescatan la matriz afirmación–prueba, el congelamiento de funciones no probadas, el timebox de canal y el
> reinicio determinista seguro. Audio, Croma, evaluación, *What-If*, exportaciones y funciones de impacto
> quedan fuera del P0. El alcance activo está en [`mvp-cuadrillas`](mvp-cuadrillas/PLAN.md).

## Regla de Oro: 100% de lo mencionado en el pitch debe funcionar en vivo

**Competencia:** Hack Infra Futuro 2026 · **Track 04:** Industrias Olvidadas  
**Equipo:** Gabriel, Tomás, Álvaro, Miguel y Matías  
**Repositorio:** `MatiAlevMe/yunta` (rama `develop`)  
**Fecha:** 5 de diciembre de 2026 (21:40 hrs)  

---

## 1. Compromiso de Alcance ("Cero Humo")

En este concurso, **toda funcionalidad mencionada como parte del producto actual debe ejecutarse en vivo frente al jurado sin excepciones**. Por lo tanto:

1. **Si no está programado y probado en el flujo E2E antes de congelar código, NO se nombra en el pitch como característica actual.**
2. Las ideas estratégicas adicionales (segundo idioma, OCR de cédulas, validación de visas transfronterizas, integraciones directas con ERPs) se presentan únicamente en una lámina explícita de **"Próximos Pasos / Roadmap Post-Hackathon"**.

---

## 2. Qué es Yunta hoy (Definición exacta y verificable)

**Yunta** es un sistema de coordinación laboral agrícola por mensajería y voz (sin app para el trabajador) que conecta a contratistas agrícolas con trabajadores de temporada mediante:

* **Publicación y postulación por audio en español** (transcripción STT + síntesis de voz con **ElevenLabs**).
* **Optimización determinista entre múltiples faenas simultáneas** (asignación de cupos sin doble compromiso).
* **Control transaccional de vacantes en tiempo real** (reserva con aceptación explícita, aviso automático **"cupos llenos, no viajes"** y reasignación dinámica cuando alguien cancela).
* **Diagnóstico prescriptivo *What-If* conectado a ejecución** (detecta por qué faltan trabajadores en una faena, ej. falta de punto de bus, y al autorizar la mejora recalcula cobertura y dispara convocatorias).
* **Evidencia normativa en vivo con Croma** (consulta citada sobre condiciones/normativa laboral agrícola adjunta a la oferta).
* **Confianza bilateral basada en hechos y cierre administrativo** (índice de cumplimiento calculado desde evaluaciones reales en base de datos + exportación de nómina CSV con sello de tiempo de aceptación).

---

## 3. Checklist Obligatorio de Funcionalidades Vivas (Lo que SÍ debe funcionar mañana)

Cada uno de los siguientes **8 puntos** debe estar 100% implementado, conectado y probado en vivo antes de la presentación:

| # | Funcionalidad que se dirá en el pitch | Prueba viva obligatoria en la demo / código | Responsable |
| :--- | :--- | :--- | :--- |
| **1** | **"Publicación y postulación por audio sin descargar app"** | El contratista envía un audio en español por **WhatsApp** (o Telegram si WhatsApp falla en los primeros 30 min) $\rightarrow$ el sistema lo transcribe, estructura los campos con Pydantic (repregunta si falta dato) y crea la oferta en DB. | Miguel + Gabriel |
| **2** | **"Respaldo normativo en tiempo real con Croma"** | Al estructurar la oferta, el backend ejecuta una consulta real a **Croma** y muestra en la tarjeta de la oferta la cita normativa obtenida (con fuente y estado honesto). | Gabriel |
| **3** | **"Convocatoria por voz natural con ElevenLabs"** | El trabajador recibe la oferta compatible en un **audio generado en vivo por ElevenLabs** (en español claro) junto con los datos clave (tarifa, horario, punto de bus) y el índice de cumplimiento del contratista. | Miguel |
| **4** | **"Matching multifaena sin doble compromiso"** | Existen **2 faenas activas simultáneas** (**Fundo A** con cupos limitados y **Fundo B** con déficit). El motor determinista asigna trabajadores compatibles sin permitir que una misma persona quede confirmada en dos horarios superpuestos. | Álvaro + Tomás |
| **5** | **"Cupos en tiempo real y aviso 'No viajes'"** | Dos trabajadores responden al último cupo de Fundo A: el primero confirma (registrando **timestamp de aceptación**); el segundo recibe de inmediato el mensaje/audio **"Cupos llenos en Fundo A, no viajes"** + la propuesta alternativa en **Fundo B**. | Tomás + Miguel |
| **6** | **"Recuperación automática ante cancelaciones"** | Un trabajador confirmado en Fundo A envía mensaje/audio cancelando $\rightarrow$ el sistema libera el cupo en base de datos, reasigna automáticamente al siguiente trabajador disponible y actualiza el dashboard en vivo. | Tomás + Álvaro |
| **7** | **"Simulador What-If conectado a ejecución real"** | Fundo B muestra déficit porque 3 trabajadores compatibles no tienen punto de recogida $\rightarrow$ en el dashboard se hace clic en **"Simular habilitar bus Sector Norte"** $\rightarrow$ el motor recalcula cobertura (ej. 60% $\rightarrow$ 100%) y dispara las convocatorias reales. | Álvaro + Matías |
| **8** | **"Confianza bilateral, nómina CSV y evidencia B0/B1/B2"** | El dashboard muestra: (a) **Índice de Cumplimiento del Contratista** calculado desde tabla `evaluations` real, (b) descarga funcional de **Nómina CSV** con timestamps, y (c) tabla de **simulación reproducible `B0 vs B1 vs B2`** (etiquetada como simulación). | Tomás + Matías |

---

## 4. Qué NO se menciona como funcionalidad actual (Va solo a la lámina de Roadmap)

Para cumplir estrictamente la regla de *"todo lo mencionado debe funcionar"*, **ningún integrante del equipo mencionará esto como algo ya construido**:

* ❌ Segundo idioma en vivo (Portugués / Criollo haitiano) $\rightarrow$ *Roadmap Fase 2*.
* ❌ Lectura OCR de cédulas de identidad o verificación automática de visas extranjeras $\rightarrow$ *Roadmap Fase 2*.
* ❌ Consulta automática de RUT en SII / Poder Judicial (si Croma solo provee consulta normativa en el endpoint disponible) $\rightarrow$ *Roadmap Fase 2*.
* ❌ Integración API directa con Mi DT, MiEst, Agrak o Agroprime $\rightarrow$ hoy solo se entrega **exportación CSV estándar**.
* ❌ Firma electrónica de contratos, cálculo de remuneraciones o pagos $\rightarrow$ *Fuera de alcance*.
* ❌ Resultados de piloto en terreno $\rightarrow$ hoy se presentan **resultados de simulación reproducible (`B0` manual vs `B1` cupo simple vs `B2` Yunta multifaena)** sobre escenarios sintéticos inspirados en Las Cabras.

---

## 5. Arquitectura Mínima para 100% Estabilidad en `develop`

```text
MatiAlevMe/yunta (branch: develop)
├── /backend        -> FastAPI + SQLite/PostgreSQL, modelos, máquina de estados, idempotencia, CSV
├── /agents         -> Extracción estructurada (LLM + Pydantic) + cliente real Croma
├── /optimization   -> Motor determinista multifaena + What-If + script simulación B0/B1/B2
├── /channels       -> Webhook WhatsApp Sandbox (timebox 30 min -> fallback Telegram)
├── /voice          -> STT (transcripción) + ElevenLabs TTS (español)
├── /frontend       -> Dashboard en tiempo real (KPIs, 2 faenas, What-If, cumplimiento, CSV, B0/B1/B2)
└── /docs           -> API.md + este blueprint
```

### Reglas técnicas de blindaje para la demo
1. **Concurrencia real:** La reserva de cupos usa transacción atómica en base de datos (`confirmados <= cupos_publicados`).
2. **Idempotencia:** Si el webhook de WhatsApp/Telegram reenvía el mismo mensaje dos veces, no duplica reservas ni mensajes.
3. **Seed de respaldo instantáneo:** Endpoint `POST /api/demo/reset` que reinicia la base de datos en 1 segundo al escenario limpio de los 2 fundos y 8 trabajadores sintéticos para ensayar o repetir la demo sin fricción.

---

## 6. Reparto Exacto de los 5 Integrantes (Arranque Inmediato)

| Integrante | Carpeta(s) | Entregables obligatorios (solo lo que va a la demo) |
| :--- | :--- | :--- |
| **1. Tomás** | `/backend` + `docs/API.md` | FastAPI, DB, estados (`Convocado -> Reservado -> Confirmado / EnEspera / Cancelado`), concurrencia atómica, `POST /api/evaluations`, `GET /api/export/csv`, `POST /api/demo/reset` y merge de PRs. |
| **2. Gabriel** | `/agents` | Extracción Pydantic desde texto transcrito (ofertas, respuestas, cancelaciones) + consulta real a **Croma** devolviendo cita normativa estructurada. |
| **3. Álvaro** | `/optimization` | Algoritmo determinista para 2 fundos + 8 trabajadores, lógica del **What-If (habilitar bus Sector Norte)** y script reproducible **`B0 vs B1 vs B2`**. |
| **4. Miguel** | `/channels`, `/voice` | Conexión real de mensajería (WhatsApp Sandbox con timebox de 30 min $\rightarrow$ Telegram), STT de audios entrantes y generación de audios en español con **ElevenLabs**. |
| **5. Matías** | `/frontend`, `/docs` | Dashboard conectado a la API real (contadores de jornadas/viajes evitados, vista 2 faenas, botón *What-If*, índice cumplimiento, descarga CSV, tabla B0/B1/B2), QA con celulares reales y guion del pitch. |

---

## 7. Guion de Demo Estrictamente Verificable (90 segundos)

1. **0–15 s (Problema):** En Las Cabras llegan 100 personas para 50 cupos y la mitad pierde el viaje, mientras otro fundo cercano tiene déficit. *(Validado en terreno y contrastado con la Dirección de Emprendimiento FEN UDD).*
2. **15–30 s (Oferta por audio + Croma en vivo):** El contratista envía un audio real $\rightarrow$ aparece la oferta estructurada en el panel junto con la **cita normativa obtenida en vivo desde Croma** y el **Índice de Cumplimiento en Terreno** del contratista.
3. **30–45 s (Multifaena + ElevenLabs + "No viajes"):** Fundo A se llena; el trabajador que llega tarde recibe el audio generado por **ElevenLabs**: *"Cupos llenos en Fundo A, no viajes. Tienes cupo disponible en Fundo B"* y acepta en vivo.
4. **45–60 s (Recuperación dinámica):** Un confirmado en Fundo A cancela por audio $\rightarrow$ el sistema reasigna automáticamente la vacante y actualiza los contadores vivos.
5. **60–75 s (What-If ejecutable + Cierre CSV):** Fundo B tiene déficit por transporte $\rightarrow$ clic en **"Simular habilitar bus Sector Norte"** $\rightarrow$ sube la cobertura en vivo y dispara la convocatoria $\rightarrow$ clic en **Descargar Nómina CSV**.
6. **75–90 s (Simulación B0/B1/B2 + Roadmap):** Mostrar tabla reproducible **B0 vs B1 vs B2** (etiquetada como simulación), mencionar en 5 segundos la lámina de **Próximos Pasos** (segundo idioma, OCR documental, integración Mi DT/Agrak) y cerrar:
   > *"Todo lo que acaban de ver está corriendo en vivo: voz sin app, cero viajes perdidos, optimización multifaena y más jornadas efectivamente trabajadas."*