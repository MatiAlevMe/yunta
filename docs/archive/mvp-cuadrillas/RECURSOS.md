# RECURSOS — mvp-cuadrillas

> Inventario de recursos de hackathon y candidatos técnicos. No es stack aprobado ni evidencia de
> integración. Ningún recurso de este documento reemplaza el ADR, el P0 congelado o la revisión de
> privacidad.

**Slug:** `mvp-cuadrillas` · **Actualizado:** `2026-12-05`

## 0. Regla principal

Este documento registra **proveedores, beneficios, uso previsto y límites**. No registra credenciales.

No incluir aquí:

- claves API, tokens, códigos de cupón ni fragmentos de claves;
- correos personales, nombres de cuenta, identificadores de facturación ni capturas del panel;
- valores de `.env`, cadenas de conexión ni secretos de ningún tipo;
- afirmaciones de que un cupón está disponible para todo el equipo: los cupones son personales y
  limitados.

Cada persona canjea su cupón desde su propia cuenta y guarda la credencial en su entorno local o en un
gestor de secretos. Si una credencial se expone, se rota; borrar el archivo no la invalida.

## 1. Matriz de recursos

| Recurso | Tipo | Beneficio declarado | Uso previsto en el MVP | Estado | Variable de entorno |
|---|---|---|---|---|---|
| **Inkling 2 Mini / Velum Labs** | Candidato técnico | API compatible con OpenAI; clave personal | Generación de texto o apoyo de agente. No asigna cupos ni decide compatibilidad. | No aprobado; requiere ADR si se usa en producto | `INKLING_API_KEY` |
| **Firecrawl** | Recurso del evento | 5.000 créditos API; búsqueda, extracción y rastreo web | Investigación, verificación de fuentes y extracción de información pública. No es dependencia del flujo de cupos. | Herramienta de apoyo; no P0 | `FIRECRAWL_API_KEY` |
| **Croma** | Recurso del evento | 1 mes de plan Hobby; 20.000 créditos | Evaluación acotada de evidencia legal (T14). No certifica, no decide cupos y no se integra sin ADR. | Línea paralela no bloqueante | `CROMA_API_KEY` |
| **ElevenLabs** | Recurso del evento | 1 mes de plan Creator; 131.000 créditos; voz y audio IA | Fuera del P0: audio, voz y transcripción están excluidos del corte vertical. Miguel lo explora como insumo. | No usar en la demo actual | `ELEVENLABS_API_KEY` |
| **Wispr Flow** | Recurso del evento | 3 meses de plan Pro; dictado por voz | Productividad personal del equipo. No es una función del producto ni del MVP. | Fuera del P0 | No aplica |
| **Markip** | Recurso del evento | Asesoría y servicios de registro de marcas; descuento para asistentes | Validar la viabilidad de la marca Yunta y alternativas. No es una función del producto. | No P0; deuda de marca | No aplica |

**Ninguna integración está probada.** La existencia de créditos o cupones no demuestra que el proveedor
funcione, que sea adecuado para el P0 ni que exista una integración aprobada. Las descripciones de
cobertura y beneficios son declaraciones del proveedor u organizador, no verificaciones del equipo.

## 2. Detalle por recurso

### 2.1 Inkling 2 Mini — Velum Labs

- **Qué es:** API compatible con OpenAI para el modelo `inkling-2-mini`.
- **Datos técnicos no secretos:**
  - Base URL: `https://inkling.velum.sh/v1`
  - Modelo: `inkling-2-mini`
  - Compatibilidad declarada: `/v1/responses` y `/v1/chat/completions`.
- **Uso previsto:** candidato para generación de texto, resúmenes o apoyo de agente. No se usa para
  asignar cupos, calcular compatibilidad ni crear confirmaciones.
- **Límite:** el LLM no es la fuente de verdad y no reemplaza las reglas deterministas del sistema
  (`PLAN.md:174`). Cualquier uso en producto requiere ADR y revisión de privacidad.
- **Credencial:** clave personal e intransferible. Se configura como `INKLING_API_KEY` en el entorno
  local; nunca se escribe en el repositorio, en este documento ni en capturas.

### 2.2 Firecrawl

- **Qué es:** API de datos web para IA. Declara búsqueda, extracción, rastreo y conversión de sitios en
  datos estructurados para agentes.
- **Beneficio del evento:** 5.000 créditos de API para extraer, rastrear y buscar en la web.
- **Uso previsto:** investigación de competencia, verificación de fuentes públicas y extracción de
  contenido para documentos de conocimiento. No es parte del flujo de cupos.
- **Límite:** toda fuente usada en el pitch o en la documentación debe tener fecha y enlace primario
  (`docs/knowledge/coordinacion-cuadrillas.md:162-178`). Un resultado de búsqueda no es una validación.
- **Credencial:** `FIRECRAWL_API_KEY` en entorno local. El cupón es personal y no se comparte.

### 2.3 Croma

- **Qué es:** API de datos gubernamentales para agentes de IA. Declara consultas de causas judiciales,
  empresas, sanciones, vehículos, licitaciones y legislación desde fuentes oficiales en nueve países.
- **Beneficio del evento:** 1 mes de plan Hobby con 20.000 créditos.
- **Uso previsto:** T14, evaluación acotada para identificar si aporta evidencia legal citable. No
  bloquea M0–M3 ni decide cupos, contratación o verificación (`PLAN.md:245-249`).
- **Límite:** no es certificador, no reemplaza asesoría jurídica y no se presenta como integración. La
  cobertura de nueve países es una declaración del proveedor, no una verificación del equipo; no se
  afirma exhaustividad, vigencia ni aplicabilidad a Chile. Antes de cualquier uso hay que definir casos
  de uso, cobertura, términos, costo, privacidad, fuente y fecha.
- **Credencial:** `CROMA_API_KEY` si se evalúa. La cuenta es personal; no se documenta el correo.
- **Enlace:** `https://platform.usecroma.com`

### 2.4 ElevenLabs

- **Qué es:** plataforma de audio con IA. Declara agentes de voz, conversión de texto a voz y
  transcripción de audio.
- **Beneficio del evento:** 1 mes de plan Creator con 131.000 créditos.
- **Uso previsto:** ninguno en el P0. Audio, transcripción y voz sintética están fuera del corte
  vertical (`PLAN.md:49`).
- **Exploración actual:** Miguel está revisando ElevenLabs como insumo. Es una exploración fuera del P0;
  no cambia el alcance, no autoriza una integración y no se usa en la demo mientras no exista un ADR.
- **Límite:** no se presenta como función actual. Si se explora después, requiere ADR, revisión de
  privacidad y una decisión sobre datos, retención y consentimiento.
- **Credencial:** `ELEVENLABS_API_KEY` solo si se hace un experimento futuro. No se incluye en el
  repositorio.

### 2.5 Wispr Flow

- **Qué es:** app de dictado por voz orientada a programar. Declara dictado de código, prompts y commits
  más rápido que teclear.
- **Beneficio del evento:** 3 meses de plan Pro con dictado ilimitado.
- **Uso previsto:** apoyo al equipo para escribir notas o documentación. No es una función del producto.
- **Límite:** no se usa para capturar datos de trabajadores ni para el flujo de cupos. No se presenta
  como parte de Yunta.
- **Credencial:** la cuenta es personal; no se documenta el correo ni el código de canje.

### 2.6 Markip

- **Qué es:** asesoría y servicios de registro de marcas. La organización del evento ofrece asesorías y
  un descuento para asistentes.
- **Uso previsto:** validar la viabilidad de la marca “Yunta” y explorar alternativas. Se relaciona con
  la deuda “Validar marca Yunta” (`HANDOFF.md`).
- **Límite:** no es asesoría legal gratuita ni garantía de registro. No se afirma disponibilidad
  comercial de la marca. No se documentan datos de la solicitud, del equipo ni de la cuenta.
- **Credencial:** no aplica.

## 3. Premios del evento

La organización declara premios por lugar y por mejor uso de algunas herramientas. Este documento no
transcribe montos ni valores: no son ingresos, financiamiento, validación de mercado ni resultados del
MVP. No se usan en el pitch como tracción ni se asume que el equipo los recibirá.

## 4. Cómo canjear sin filtrar datos

1. Cada persona entra al portal o canal oficial indicado por el organizador del hackathon.
2. Canjea el cupón desde su propia cuenta, usando el correo con el que se inscribió.
3. Guarda la credencial en un gestor de secretos o en un `.env` local ignorado por Git.
4. Configura solo los nombres de variables en `.env.example`; nunca los valores.
5. No pega códigos, claves ni correos en issues, commits, capturas, documentos compartidos ni mensajes
   grupales.
6. Si una credencial se filtra, se rota de inmediato y se registra el incidente según `SECURITY.md`.

### Variables de entorno esperadas

```text
INKLING_API_KEY=
INKLING_BASE_URL=https://inkling.velum.sh/v1
INKLING_MODEL=inkling-2-mini
FIRECRAWL_API_KEY=
CROMA_API_KEY=
ELEVENLABS_API_KEY=
```

Los valores reales no se versionan. `INKLING_BASE_URL` e `INKLING_MODEL` son datos técnicos no secretos;
las claves vacías son solo nombres de variables.

## 5. Qué no se puede afirmar

- Que Inkling, Firecrawl, Croma, ElevenLabs, Wispr Flow o Markip estén integrados en Yunta.
- Que un cupón garantice disponibilidad, costo cero o vigencia para todo el equipo.
- Que una herramienta de IA asigne cupos, verifique identidad o certifique cumplimiento.
- Que Croma reemplace revisión legal o que ElevenLabs sea parte del P0.
- Que Markip garantice el registro de la marca o que “Yunta” esté disponible.
- Que un premio del evento sea ingreso, financiamiento o validación del producto.
- Que una prueba de proveedor equivale a validación de mercado, canal o impacto.

## 6. Relación con el plan

- **Inkling y Firecrawl** son candidatos de apoyo; su uso en producto requiere ADR y revisión de
  privacidad.
- **Croma** pertenece a T14 y no bloquea el P0.
- **ElevenLabs** está en exploración por Miguel, fuera del P0; no se usa en demo, prototipo ni pitch como
  función actual.
- **Wispr Flow** es productividad del equipo, no producto.
- **Markip** apoya la validación de marca; no cambia el P0 ni autoriza el uso comercial del nombre.
- La decisión de stack y canal sigue en T1, no en este inventario.

## 7. Referencias

- Plan y tareas: `PLAN.md`
- Estado real: `HANDOFF.md`
- Arranque y reparto: `ARRANQUE.md`
- Roles: `ROLES.md`
- Decisión de producto: `docs/decisions/0002-seleccion-coordinacion-cuadrillas.md`
- Especificación del MVP: `docs/plans/2026-12-05-mvp-cuadrillas.md`
- Publicación segura: `docs/guides/publicacion-segura.md`
- Seguridad: `SECURITY.md`
