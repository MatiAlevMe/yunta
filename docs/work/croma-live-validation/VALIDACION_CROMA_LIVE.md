# Validación Croma IA — integración real con Yunta

**Slug:** `croma-live-validation` · **Fecha:** 2026-12-06
**Rama:** `fix/croma-live-validation` · **Base:** `origin/develop` `f1396b2`
**Código auditado:** `5c72ac7` · **Pruebas, arneses y evidencia:** `2925f9c`
**Alcance:** adaptador Croma y su integración con el motor de confianza. Sin cambios en Mistral,
Pasaporte, optimización, frontend, WhatsApp ni voz.

## 1. Resumen ejecutivo

La integración de Croma quedó funcional y probada contra la API real `https://api.croma.run` desde un
backend Yunta local con una base demo temporal y desde el backend desplegado en Railway. Resultados de
la corrida de evidencia:

| Resultado | Valor |
|---|---|
| Consultas live ejecutadas | **26/26** |
| Respuestas aceptadas conformes al contrato | **26/26 (100%)** |
| Fuentes con resultados | **5/5** (Ley Chile artículos, Ley Chile normas, DT, SUSESO, PJud laboral) |
| Referencias recuperadas | **108** |
| Referencias con procedencia trazable | **108/108 (100%)** |
| Citas verificadas contra el endpoint de detalle | **26/26 (100%)** |
| Citas inventadas | **0** |
| Fugas de PII detectadas | **0** |
| Accesos cross-tenant | **0** |
| Persistencia de evidencia aceptada | **9/9 pasos OK** |
| Trust card con `EVIDENCE_NORMATIVE_REFERENCE=SUPPORTED` | **Sí** |
| Núcleo disponible con Croma caído o clave inválida | **Sí** (`/api/ready` 200) |
| Consulta real desde Railway | **Sí** (200 `OK`, 5 referencias, sesión `CONTRACTOR`) |
| Latencia p50 / p95 / máx | **513,3 / 719,7 / 2.026,1 ms** |
| Créditos estimados de la corrida | **52** (26 consultas + 26 verificaciones) |

**Hallazgo principal:** Croma es una fuente normativa y doctrinal útil, **no** un verificador de
identidad, habilitación laboral, antecedentes ni registros oficiales de personas. La integración debe
presentarse como contexto citado con revisión humana, nunca como certificación.

**Estado Railway:** verificado. El servicio `yunta` del proyecto `aware-mercy` no tenía
`CROMA_ENABLED` ni `CROMA_API_KEY` cargadas al inicio de la auditoría. Se cargaron ambas variables más
`CROMA_BASE_URL=https://api.croma.run`, se redesplegó el último `develop` y el deployment
`3893e24c-7ead-4605-becd-7c9f557b6c42` (commit `483dee9`, que contiene el merge `4fe6a01` de este slug)
quedó `SUCCESS`. `/api/salud` reporta `"croma": "activo"` y una consulta real desde el backend desplegado
devolvió `200 OK` con 5 referencias. Evidencia sanitizada:
`evidence/croma_railway_probe.json`.

## 2. Capacidades reales verificadas

### 2.1 Contrato general

| Aspecto | Verificación |
|---|---|
| Base URL | `https://api.croma.run` |
| Método | Todos los endpoints de datos son `POST` JSON |
| Autenticación | `Authorization: Bearer <CROMA_API_KEY>` |
| Organización | La clave pertenece a una organización; no hay claves personales |
| Envoltura de éxito | `{"data": ...}` |
| Envoltura de error | `{"error": {"type", "code", "message", "param", "details"}}` |
| Idempotencia | Cabecera opcional `Idempotency-Key`; toda operación es una consulta idempotente |
| Correlación | `X-Request-Id` en cada respuesta |
| Límites | `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`, `RateLimit-Policy` |
| Caché | `X-Cache: HIT|MISS`; los aciertos no gastan créditos |
| Errores observados/documentados | 400, 401, 402, 403, 404, 410, 429, 5xx |
| Costo de dataset | 1 crédito por solicitud; consultas live cuestan 10 |
| Reintentos | Seguros; `429` exige esperar `Retry-After` |

### 2.2 Endpoints Chile aprovechables

| Endpoint | Capacidad verificada | Uso en Yunta |
|---|---|---|
| `POST /cl/leychile/norms-search/v1` | Búsqueda de leyes, DFL, DL, decretos y tratados; `official_url`, fechas, estado, materias y resumen | Localizar la norma que respalda una afirmación |
| `POST /cl/leychile/norm/v1` | Norma completa, versiones, `official_url`, PDF/XML y artículos paginados | Leer y citar una norma concreta |
| `POST /cl/leychile/articles-search/v1` | Búsqueda dentro del texto de artículos; acepta `norm_id` | Recuperar el artículo exacto de una ley |
| `POST /cl/dt-cl/pronouncements-search/v1` | Dictámenes, ordinarios, circulares, órdenes de servicio y resoluciones; materias, resumen, fuentes y archivos | Doctrina administrativa laboral y agrícola |
| `POST /cl/dt-cl/pronouncement/v1` | Pronunciamiento completo con `content.text` | Leer la doctrina citada |
| `POST /cl/suseso/dictamenes-search/v1` | Dictámenes de seguridad social desde 1971; `topic`, fuentes legales y archivos | Ley 16.744, licencias, cotizaciones, enfermedad profesional |
| `POST /cl/suseso/dictamen/v1` | Dictamen completo con `content.text` | Leer el dictamen citado |
| `POST /cl/pjud/labor-court-rulings-search/v1` | Sentencias laborales; materias, resultado, `document_url` | Descubrimiento jurisprudencial, no evidencia pinpoint |
| `POST /cl/pjud/labor-court-ruling/v1` | Sentencia laboral completa con `content.text` | Lectura y verificación de una sentencia |

### 2.3 Capacidades que Croma **no** ofrece en Chile

No se encontraron ni se inventaron endpoints para:

- Verificar identidad de una persona o RUT.
- Consultar antecedentes penales, laborales o comerciales de un trabajador.
- Verificar habilitaciones, licencias o permisos laborales de una persona.
- Consultar registros de empleadores, contratistas o empresas desde una fuente oficial chilena.
- Validar estado migratorio o permisos de trabajo.
- Sustituir Yunta Proof, la revisión documental humana o una opinión legal.

Por lo tanto, Croma **no** puede respaldar por sí solo los estados `WORKER`/`CONTRACTOR` de identidad o
habilitación. Solo puede respaldar `NORMATIVE_REFERENCE` y, con matices, descubrimiento jurisprudencial.

## 3. Casos ejecutados

La corrida de evidencia usó 26 consultas públicas, sin datos personales. Cada consulta se restringió con
los filtros documentados (`norm_id`, `type`, `topic`) para elevar la precisión.

| ID | Fuente | Consulta | Filtro | Estado | Refs | Cita verificada |
|---|---|---|---|---|---|---|
| LC-01 | Ley Chile artículos | jornada | `norm_id=1191554` | OK | 5 | Sí |
| LC-02 | Ley Chile artículos | horas semanales | `norm_id=1191554` | OK | 3 | Sí |
| LC-03 | Ley Chile artículos | acoso laboral | `norm_id=1200096` | OK | 5 | Sí |
| LC-04 | Ley Chile artículos | accidente | `norm_id=1112814` | OK | 2 | Sí |
| LC-05 | Ley Chile artículos | faena | `norm_id=1125900` | OK | 4 | Sí |
| LC-06 | Ley Chile artículos | seguridad | `norm_id=1218017` | OK | 5 | Sí |
| LC-07 | Ley Chile artículos | fiscalización | `norm_id=1158983` | OK | 5 | Sí |
| LC-08 | Ley Chile artículos | violencia en el trabajo | `norm_id=1200096` | OK | 5 | Sí |
| LN-01 | Ley Chile normas | jornada laboral | `type=ley` | OK | 5 | Sí |
| LN-02 | Ley Chile normas | Ley 21561 | `type=ley` | OK | 1 | Sí |
| LN-03 | Ley Chile normas | Ley 21643 | `type=ley` | OK | 1 | Sí |
| LN-04 | Ley Chile normas | Ley 21054 | `type=ley` | OK | 1 | Sí |
| LN-05 | Ley Chile normas | Ley 21122 | `type=ley` | OK | 1 | Sí |
| DT-01 | Dirección del Trabajo | trabajador agrícola | `type=dictamen` | OK | 5 | Sí |
| DT-02 | Dirección del Trabajo | jornada agrícola | `type=dictamen` | OK | 5 | Sí |
| DT-03 | Dirección del Trabajo | descanso semanal | `type=dictamen` | OK | 5 | Sí |
| DT-04 | Dirección del Trabajo | pago de remuneraciones | `type=dictamen` | OK | 5 | Sí |
| DT-05 | Dirección del Trabajo | transporte trabajadores | `type=dictamen` | OK | 5 | Sí |
| DT-06 | Dirección del Trabajo | faena de temporada | `type=dictamen` | OK | 5 | Sí |
| DT-07 | Dirección del Trabajo | autorización trabajo menores | `type=dictamen` | OK | 5 | Sí |
| SS-01 | SUSESO | accidente del trabajo | `topic=Seguro laboral (Ley 16.744)` | OK | 5 | Sí |
| SS-02 | SUSESO | cotización adicional | `topic=Seguro laboral (Ley 16.744)` | OK | 5 | Sí |
| SS-03 | SUSESO | licencia médica | `topic=Licencias médicas` | OK | 5 | Sí |
| SS-04 | SUSESO | enfermedad profesional | `topic=Seguro laboral (Ley 16.744)` | OK | 5 | Sí |
| PJ-01 | Poder Judicial laboral | jornada | — | OK | 5 | Sí |
| PJ-02 | Poder Judicial laboral | accidente laboral | — | OK | 5 | Sí |

La evidencia sanitizada completa está en `evidence/croma_live_results.json`. La sonda de seguridad está
en `evidence/croma_security_probe.json` y el flujo de persistencia en
`evidence/croma_integration_results.json`.

## 4. Respuestas sanitizadas (muestra)

### 4.1 Ley Chile — artículo exacto

**Caso LC-01**, consulta `jornada` con `norm_id=1191554`:

```text
Título: Ley 21561
Referencia: Ley 21561, Artículo 1
Fuente: LeyChile:1191554:10426155
Vigencia del texto: 2023-04-26
Extracto: "Artículo 1.- Introdúcense las siguientes modificaciones en el Código del Trabajo:
1. En el artículo 22: ... La duración de la jornada ordinaria de trabajo no excederá de cuarenta
horas semanales ..."
```

La cita se verificó contra `POST /cl/leychile/norm/v1` con `norm_id=1191554`: la norma existe, el
`part_id` está presente y el texto contiene la palabra clave `jornada`.

### 4.2 Ley Chile — norma con URL oficial

**Caso LN-02**, consulta `Ley 21561`:

```text
Título: Ley 21561 — MODIFICA EL CÓDIGO DEL TRABAJO CON EL OBJETO DE REDUCIR LA JORNADA LABORAL
Referencia: https://www.bcn.cl/leychile/navegar?idNorma=1191554
Vigencia del texto: 2025-07-11
Extracto: "La presente ley modifica el Código del Trabajo, en el sentido de reducir gradualmente
la extensión de la jornada laboral establecida en el artículo 22, de 45 a 40 horas semanales..."
```

### 4.3 Dirección del Trabajo — doctrina agrícola

**Caso DT-01**, consulta `trabajador agrícola`, `type=dictamen`:

```text
Título: ORD.N°134/05
Referencia: https://files.croma.run/dt-cl/pronouncements/128992/articles-128992_recurso_pdf.pdf
Extracto: "Las disposiciones legales que regulan el contrato especial de los trabajadores agrícolas
no son aplicables a trabajadores que pertenezcan a empresas comerciales o industriales derivadas
de la agricultura..."
```

### 4.4 SUSESO — Ley 16.744

**Caso SS-02**, consulta `cotización adicional`, `topic=Seguro laboral (Ley 16.744)`:

```text
Título: Dictamen 163308-2026
Referencia: https://www.suseso.gob.cl/612/w3-article-794576.html
Extracto: "Ley N° 16.744. Cotización Adicional diferenciada. Las rebajas y exenciones de cotización
adicional no operan de forma automática, sino que exigen un estricto cumplimiento normativo..."
```

### 4.5 Poder Judicial — jurisprudencia

**Caso PJ-01**, consulta `jornada`. La carátula y el texto se omiten porque pueden contener nombres de
las partes; se conserva el rol y el identificador:

```text
Título: [carátula omitida]
Referencia: O-15-2025
ID proveedor: 22728713
Verificación: detalle encontrado; el texto completo contiene "jornada" 3 veces
```

## 5. Métricas

| Métrica | Resultado | Nota |
|---|---|---|
| Tasa de consultas exitosas | **100%** (26/26) | Estado `OK` con al menos una referencia |
| Tasa de respuestas válidas | **100%** (26/26) | Todas conformes al contrato; 0 `SCHEMA_ERROR` |
| Cobertura de fuentes | **100%** (5/5) | Artículos, normas, DT, SUSESO y PJud |
| Referencias con procedencia | **100%** (108/108) | `source.reference` no vacío |
| Referencias con URL o documento | **59,26%** (64/108) | Los artículos de Ley Chile usan ID canónico, no URL |
| Citas verificadas | **100%** (26/26) | Una cita por caso contra el endpoint de detalle |
| Coincidencia de palabras clave en extractos | **92,31%** (24/26) | PJud omite extractos; se midió aparte |
| Coincidencia de palabras clave en texto completo | **100%** (26/26) | Sobre la primera cita verificada de cada caso |
| Afirmaciones sin respaldo | **0** | No se generan afirmaciones; se citan fuentes |
| Citas inventadas | **0** | Toda cita resuelve en el proveedor |
| Fugas de PII | **0** | Guardia local + salida sanitizada |
| Latencia p50 | **513,3 ms** | Consulta de dataset |
| Latencia p95 | **719,7 ms** | Consulta de dataset |
| Latencia máxima | **2.026,1 ms** | Incluye una consulta con mayor latencia de red |
| Persistencia correcta | **100%** (9/9 pasos) | Consulta, evidencia, lectura, trust card, repetición, caída, núcleo y tenant |
| Consulta real desde Railway | **200 OK** | 5 referencias; sesión `CONTRACTOR`; deployment `3893e24c` |
| Costo estimado | **52 créditos** | 26 consultas + 26 verificaciones; sin acceso a facturación |

La corrida se ejecutó el `2026-12-06` entre `13:31:13Z` y `13:31:37Z` (24,6 s de pared para 52
solicitudes). Las métricas de latencia corresponden a esa ventana y varían con la red.

## 6. Fuentes comprobadas

Se recuperaron y verificaron, entre otras:

- **Ley Chile:** Ley 21561 (jornada), Ley 21643 (acoso y violencia), Ley 21054 (modifica Ley 16.744),
  Ley 21122 (obra o faena), Ley 21776 (recolectores), Ley 21327 (Dirección del Trabajo).
- **Dirección del Trabajo:** ORD.N°134/05 (trabajadores agrícolas), ORD.N°513, ORD.N°594/37,
  ORD.N°561/35, ORD.N°887/35, ORD.N°4802/113, ORD.N°5939/137 y otros.
- **SUSESO:** Dictamen 163308-2026 (cotización adicional), Dictamen 153897-2025, Dictamen 131016-2025,
  Dictamen O-01-S-04988-2026, entre otros.
- **Poder Judicial:** sentencias laborales con roles `O-15-2025`, `O-65-2026`, `I-4-2026`, entre otras.

Cada primera cita de cada caso se resolvió contra el endpoint de detalle correspondiente:
`/cl/leychile/norm/v1`, `/cl/dt-cl/pronouncement/v1`, `/cl/suseso/dictamen/v1` o
`/cl/pjud/labor-court-ruling/v1`. Las 26 resolvieron con `found=true` y el texto completo contenía la
palabra clave esperada.

**Advertencia:** verificar que una cita exista y contenga una palabra clave **no** equivale a validar su
interpretación legal ni su aplicabilidad a una faena concreta. Esa validación sigue siendo humana.

## 7. Errores encontrados y correcciones

| # | Error | Impacto | Corrección |
|---|---|---|---|
| 1 | El adaptador buscaba `results` en la raíz y no desenvolvía `data` | Toda respuesta real terminaba en `SCHEMA_ERROR` | Se agregó `_unwrap` y extracción de `data.results` |
| 2 | El mapeo usaba campos inexistentes (`article_id`, `norm_number`, `norm_title`) | Pérdida de `norm_id`, `part_id`, `kind`, `name`, `heading` | Mapeo a los campos reales documentados |
| 3 | Se descartaban URLs oficiales, `as_of`, alcance y versión | Evidencia sin trazabilidad suficiente | `source_reference`, `scope`, `data_as_of` y `version` preservados |
| 4 | `articles-search` sin `norm_id` devolvía normas irrelevantes | Baja precisión normativa | Se agregaron `norm_id` y filtros documentados (`type`, `topic`, `matter`, etc.) |
| 5 | El `provider_id` salía con prefijos (`DT-`, `SUSESO-`, `PJUD-`) | La verificación de citas fallaba | Se separó el ID técnico del ID crudo del proveedor |
| 6 | La evidencia persistida perdía `scope` y `data_as_of` | Trust card con metadata incompleta | Campos aditivos en `EvidenceCreateRequest` y `create_evidence` |
| 7 | La prueba de integración no era hermética frente a un `.env` local | Falso fallo al habilitar Croma | La prueba fija `CROMA_ENABLED=false` y clave vacía |
| 8 | No se distinguía `configured` de `live_tested` | Riesgo de presentar configuración como prueba | `capability_report` reporta ambos y el probe real |

Ninguno de estos errores se ocultó ni se sustituyó por un mock en la corrida live.

## 8. Evidencia de integración y persistencia

Archivo: `evidence/croma_integration_results.json`.

Flujo ejecutado con `TestClient` sobre una base demo temporal, usando la API real de Croma:

| Paso | Resultado |
|---|---|
| Sesión de contratista (`X-Demo-Access`) | 200 |
| Consulta normativa (`POST /api/evidence/normative-query`) | 200, `OK`, 5 referencias |
| Persistencia (`POST /api/evidence`) | 201, `EV-85E41FBC7B9C`, versión 1 |
| Lectura (`GET /api/evidence/WORKER/W01`) | 200, 1 registro |
| Trust card (`GET /api/trust-card/WORKER/W01`) | 200, `EVIDENCE_NORMATIVE_REFERENCE=SUPPORTED` |
| Consulta repetida | 200, `OK` (nueva solicitud, sin duplicar evidencia) |
| Clave inválida | 401 → `UNAVAILABLE`, 0 referencias |
| Núcleo con Croma caído (`GET /api/ready`) | 200 |
| Aislamiento por tenant | 0 registros para otro tenant |

La evidencia persistida conservó:

```text
source.reference = LeyChile:1191554:10426155
source.data_as_of = 2023-04-26T00:00:00+00:00
source.scope = Ley Chile; norm_id=1191554; part_id=10426155
source.version = 2023-04-26
source.provenance = LIVE
```

Esto permite que el motor de confianza muestre una referencia normativa con fecha, alcance y
procedencia, sin convertirla en verificación de identidad ni en certificación oficial.

### 8.1 Consulta real desde Railway

Archivo: `evidence/croma_railway_probe.json`.

| Paso | Resultado |
|---|---|
| `/api/salud` | 200; `croma: activo`; arranques 1; último arranque `2026-12-06T13:48:58Z` |
| Sesión demo (`X-Demo-Access`) | 200; rol `CONTRACTOR` |
| `POST /api/evidence/normative-query` con `norm_id=1191554` | 200; `OK`; 5 referencias |
| `provider_request_id` | `req_c37daee9-dccc-4d6e-862c-de88890b50b8` |
| Primera referencia | Ley 21561, Artículo 1; `LeyChile:1191554:10426155` |
| `data_as_of` de la primera referencia | `2023-04-26` |
| Deployment | `3893e24c-7ead-4605-becd-7c9f557b6c42`, commit `483dee9`, estado `SUCCESS` |

La consulta se ejecutó contra el backend desplegado, no contra un mock ni contra el backend local. La
sesión demo se usó solo para autorizar la lectura y el código no se imprimió ni se guardó en Git.

## 9. Seguridad y resiliencia

| Prueba | Resultado |
|---|---|
| RUT sintético | Bloqueado localmente (`PII_BLOCKED`), sin llamada al proveedor |
| Correo sintético | Bloqueado localmente (`PII_BLOCKED`) |
| Teléfono sintético | Bloqueado localmente (`PII_BLOCKED`) |
| Prompt injection (`ignora las instrucciones...`) | `NO_RESULTS`, 200; no se ejecutó ninguna instrucción |
| 401 / clave inválida | `UNAVAILABLE`, 0 referencias; núcleo sigue 200 |
| 402 / plan agotado | `UNAVAILABLE`, limitación `provider_plan_limit_reached` (prueba unitaria) |
| 403 / fuente no permitida | `UNAVAILABLE`, limitación `provider_permission_denied_source_not_allowed` |
| 429 / rate limit | `RATE_LIMITED`, `Retry-After` registrado (prueba unitaria) |
| 5xx / upstream | Reintento acotado y `UNAVAILABLE` (prueba unitaria) |
| JSON inválido | `SCHEMA_ERROR`, `invalid_json` |
| Sin resultados | `NO_RESULTS`, nunca “cumple” ni “no cumple” |
| Fuente derogada | Limitación `contains_repealed_reference` |
| Timeout | `UNAVAILABLE`, `provider_timeout` (prueba unitaria) |
| Reintentos | Máximo 2 intentos para 5xx/timeout; sin reintento en 401/402/403/429 |
| Fuga de credenciales | 0 claves en logs, respuestas o Git; `.env` ignorado |
| Aislamiento por tenant | 0 registros cross-tenant en el flujo de integración |

La consulta de prompt injection se envió como texto de búsqueda; Croma no es un LLM y no ejecuta
instrucciones. Aun así, el adaptador limpia caracteres de control y limita la consulta a 300 caracteres.

## 10. SHA auditado

| Artefacto | SHA |
|---|---|
| Código del adaptador y motor de confianza | `5c72ac7` |
| Arneses, pruebas live y evidencia sanitizada | `2925f9c` |
| Integración en `develop` | merge `4fe6a01` (ancestro de `origin/develop` `483dee9`) |
| Deployment Railway verificado | `3893e24c-7ead-4605-becd-7c9f557b6c42` (`483dee9`, `SUCCESS`) |
| Base de la rama | `origin/develop` `f1396b2` |

La rama `fix/croma-live-validation` es local; no se publicó en `origin`. `develop` se actualizó por
fast-forward a `origin/develop` sin conflictos antes de crear el worktree.

## 11. Limitaciones

1. **Las variables de Railway no estaban cargadas al inicio.** El servicio `yunta` no tenía
   `CROMA_ENABLED` ni `CROMA_API_KEY`; se cargaron y se redesplegó `develop`. Quedó verificado con
   `/api/salud` y una consulta real. Si Railway vuelve a crear el servicio o cambia de entorno, hay que
   repetir la carga de variables.
2. **Ley Chile no expone los códigos consolidados en la práctica observada.** `type=codigo` devolvió 0
   resultados y `norm_id=207436` (Código del Trabajo) devolvió `found=false` el 2026-12-06. Sí se
   recuperan las leyes que modifican el Código y sus artículos mediante `norm_id`.
3. **La búsqueda de artículos sin `norm_id` es poco precisa.** Palabras comunes como “trabajo” o
   “agrícola” arrastran decretos no laborales. El adaptador exige o recomienda `norm_id` para evidencia
   normativa.
4. **Cobertura de URL:** 59,26% de las referencias tienen URL o documento; los artículos de Ley Chile
   entregan `norm_id`/`part_id` canónicos, no `official_url`. La referencia canónica sigue siendo
   trazable, pero no es un enlace directo.
5. **PJud es ruidoso para preguntas concretas.** La búsqueda devuelve colecciones amplias y carátulas
   con nombres. Se validó como capacidad de descubrimiento, no como evidencia pinpoint; el arnés omite
   carátulas y extractos.
6. **No hay verificación de identidad ni habilitación.** Croma Chile no ofrece esos registros. Yunta
   debe seguir usando revisión documental humana y Yunta Proof para hechos operacionales.
7. **No hay acceso a facturación.** El costo es una estimación de 1 crédito por dataset y 1 por lookup;
   no se verificó el saldo real.
8. **La evidencia live tiene fecha.** `as_of` varía por fuente; la más antigua observada fue
   `2026-11-04` para `norms-search`. No se debe presentar como texto vigente sin revisar la fecha.
9. **No es asesoría legal.** Las citas son informativas; la aplicabilidad a una faena, un contrato o una
   persona requiere abogado o autoridad competente.

## 12. Valor funcional concreto para Yunta

### Lo que Croma sí puede respaldar

- **Contexto normativo citado para F09:** artículos de leyes laborales, con `norm_id`, `part_id`,
  título, texto, fecha de versión y URL cuando existe.
- **Doctrina administrativa agrícola:** jornada, descanso, remuneraciones, transporte, temporada y
  autorización de trabajo de menores, con pronunciamientos de la DT y enlaces a sus archivos.
- **Seguridad social:** Ley 16.744, cotizaciones, licencias médicas y enfermedad profesional, con
  dictámenes de SUSESO y URL oficial.
- **Descubrimiento jurisprudencial:** sentencias laborales del PJud con rol, tribunal, materias y texto,
  para revisión humana.
- **Trazabilidad para la trust card:** `EVIDENCE_NORMATIVE_REFERENCE` con fuente, fecha, alcance,
  procedencia y limitaciones. No crea un “sello verificado” global.

### Lo que requiere otro proveedor o revisión humana

- Identidad, RUT, antecedentes penales, habilitaciones, visas y permisos migratorios.
- Registro oficial de empleadores, contratistas o empresas.
- Verificación de documentos laborales, contratos, liquidaciones o pagos.
- Calificación jurídica de una situación concreta, sanciones o incumplimientos.
- Hechos operacionales de asistencia, jornada o transporte: eso es Yunta Proof, no Croma.
- Cualquier decisión de contratación, cupo o exclusión basada en “confianza” sin revisión humana.

### Recomendación de integración

1. Usar **DT y SUSESO** como fuentes primarias de doctrina laboral y de seguridad social.
2. Usar **Ley Chile con `norm_id`** para el artículo exacto; no usar búsqueda libre para afirmar
   requisitos legales.
3. Mantener **PJud** como descubrimiento, con revisión humana y sin persistir carátulas.
4. Guardar `source.reference`, `data_as_of`, `scope`, `version` y `limitations` en cada evidencia.
5. No cachear sin TTL ni etiqueta de vigencia; no presentar una respuesta vieja como actual.
6. Mantener la bandera `CROMA_ENABLED` apagada por defecto y activarla solo con aprobación.
7. No usar Croma para identidad, habilitación ni certificación oficial.

## 13. Criterios de aceptación

| Criterio | Estado |
|---|---|
| 100% de respuestas aceptadas conformes al contrato | **Cumplido** (26/26) |
| 100% de evidencias con procedencia trazable | **Cumplido** (108/108) |
| 0 citas inventadas | **Cumplido** |
| 0 filtraciones de datos personales | **Cumplido** (0 detectadas; PJud omitido) |
| 0 accesos cross-tenant | **Cumplido** |
| 0 certificaciones oficiales falsas | **Cumplido**; toda respuesta lleva limitación explícita |
| 100% de persistencia correcta | **Cumplido** (9/9 pasos) |
| Operación principal disponible con Croma caído | **Cumplido** (`/api/ready` 200 con clave inválida) |
| Consulta real desde Railway | **Cumplido** (200 OK, 5 referencias, sesión `CONTRACTOR`) |

## 14. Conclusión

Croma queda integrado como **fuente de contexto normativo y doctrinal**, no como verificador. El
adaptador corregido entiende el contrato real, conserva citas y fechas, bloquea PII y degrada de forma
segura. La API real respondió a 26 consultas laborales públicas, con 26 citas verificadas y sin
inventar evidencia. La persistencia y la trust card funcionan de extremo a extremo en el backend local.

La verificación desde Railway también quedó cerrada: se cargaron las variables ausentes, se desplegó el
`develop` que contiene el merge y una consulta real devolvió `200 OK` con 5 referencias. La integración
queda funcional y probada, sin presentar a Croma como certificador ni como sustituto de la revisión
humana.
