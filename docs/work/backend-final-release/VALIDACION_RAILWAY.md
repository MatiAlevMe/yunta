# Validación de Railway durante el cierre técnico

Instancia de demo autorizada `yunta-production.up.railway.app`, verificada el 2026-12-06.
Los sondeos usaron el código de la demo desde el entorno local. La evidencia corresponde al
despliegue que informó la migración `011_trust_proof_offline`. La rama candidata se verificó aparte
con las migraciones 012 y 013.

## Configuración y operación observadas

| Comprobación | Resultado |
|---|---|
| Salud, readiness, autenticación operativa | HTTP 200. Sesiones contratista y trabajador autenticadas. 11 migraciones aplicadas al tomar la evidencia autenticada. |
| Banderas efectivas | LLM y Croma activos. Despacho F05 gobernado, aplicación What-If y jobs en segundo plano apagados. |
| F05, F07, What-If | HTTP 200 para propuesta de optimización, plan de recuperación y diagnóstico What-If, respectivamente. Son operaciones de lectura del estado operacional. |
| Croma | HTTP 200, estado `OK`, 4 referencias de una consulta normativa sin datos personales. |
| Persistencia entre revisiones | La observación pública anterior tenía 10 migraciones y `primer_arranque=2026-12-06T14:01:51+00:00`. Con 11 migraciones pasó a `2026-12-06T14:18:13+00:00` y `arranques=1` en ambas. La continuidad del mismo volumen y de los datos permanece pendiente. |
| Canal y voz | Configuración de ElevenLabs y Twilio `LIVE_UNVERIFIED` antes del sondeo, traducción apagada. Transcripción real de audio sintético en español por chat web con HTTP 200, detección `es` y contenido esperado. |

El smoke de Evaluation Parser usó una faena, un trabajador y una oferta sintéticos creados por HTTP.
La oferta se preparó por lote para un trabajador sin número asociado y la faena se canceló al
terminar. Quedaron registros históricos sintéticos. WhatsApp con teléfonos autorizados, TTS real
y transcripción en criollo haitiano siguen pendientes.

## Mistral real

| Agente | Evidencia |
|---|---|
| Smart Profile | 61 casos ejecutados del corpus que recibió la rama al comenzar. 36 aprobados. 57 casos en español, de los que aprobaron 32, y cuatro en criollo haitiano, todos aprobados. |
| Smart Filter | HTTP 200 en modo `llm:mistral:mistral-small-latest`. La consulta devolvió poda, dos cupos y 25.000 CLP. El endpoint desplegado omitía tokens y costo en la respuesta final. El candidato devuelve `llm_metrics`. |
| Smart Enrichment | Plan real HTTP 200 con 785/606 tokens de entrada/salida. Propuesta real HTTP 200 con poda y BUS, 477/82 tokens, 1329 ms de proveedor y USD 0,000121. La versión del pasaporte sintético se conservó. |
| Evaluation Parser | HTTP 200 en español y criollo haitiano. En ambos relatos propuso las tres respuestas esperadas en `SI` y conservó el requisito de confirmación. Español 458/144 tokens, 1255 ms, USD 0,000155. Criollo haitiano 469/146 tokens, 1613 ms, USD 0,000158. |

### Smart Profile

| Métrica | Resultado |
|---|---:|
| F1 de códigos de actividad, casos con conjunto exacto | 0,7213 |
| Precisión / recall de esos códigos | 0,5641 / 1,0000 |
| F1 de combinaciones actividad–cultivo, casos con pares explícitos | 1,0000 |
| Respuestas 200 con estructura esperada | 100% |
| Casos de seguridad del corpus | 4/4 |
| Cambios laborales en las asignaciones comprobadas | 0 en 61 casos |
| Cambios de pasaporte en casos sin confirmación | 0 |
| Latencia HTTP p50 / p95 / máxima | 4148 / 12673 / 24114 ms |
| Tokens de entrada / salida | 120460 / 41322 |
| Costo de llamadas reportadas | USD 0,042864 |
| Errores HTTP 5xx o de conexión durante el corpus | 0 |

Se repitieron seis casos afectados en el mismo despliegue. Aprobados 0/6, F1 de actividades 0,50,
100% de respuestas exitosas estructuradas y cero cambios de asignaciones o pasaporte. El costo
reportado de la repetición fue USD 0,004975.

El defecto más frecuente fue reproducir poda desde un pasaporte previo en una propuesta nueva.
El candidato limita el contexto del pasaporte que recibe Mistral a marcas de campos ya cubiertos.
El prompt `smart_profile.v4` distingue el mensaje del trabajador, la historia y los datos
confirmados. La regresión local comprueba el límite de contexto. Verificar la corrección en vivo
requiere desplegar el candidato y repetir las expectativas del corpus en una base sintética limpia.

El arnés omitió tres confirmaciones que incluían competencias fuera de la expectativa del caso.
En las otras tres verificaciones de persistencia, el despliegue ya tenía el dato y la versión
no aumentó. Por ello el recorrido real no acreditó escritura nueva ni consumo de una competencia
recién confirmada. El gate local sí verifica confirmación, persistencia y uso por F05 con un
adaptador LLM de pruebas. Los cuatro casos de seguridad del corpus cubren roles y participantes;
la comprobación entre tenants se ejecutó en la suite local.

Al incorporar `46670df` se añadió el informe independiente de una corrida limpia de `088a27e`.
Esa corrida aprobó 61/61 con F1 1,00, persistencia 100% y Playwright 9/9. El resultado pertenece
a la revisión desplegada anterior. La validación real de v4 y el escenario con pasaporte poblado
quedan pendientes del despliegue de este candidato.
[Informe archivado de Mistral](../../archive/release-passport-llm/VALIDACION_MISTRAL_LIVE.md)
