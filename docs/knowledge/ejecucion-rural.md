# Capa de ejecución rural

> Tesis incorporada desde las propuestas del equipo el 2026-12-05: el problema no es construir otro
> visor de mapas, sino convertir señales fragmentadas en acciones verificables por el usuario.

## Problema de información

Chile ya dispone de múltiples sistemas públicos relacionados con riesgo agroclimático e incendios.
Entre ellos:

| Sistema | Uso | Límite para el usuario de terreno |
|---|---|---|
| [AGROMET / agrometeorología INIA](https://agrometeorologia.cl/) | Estaciones y datos agroclimáticos | Requiere buscar estación y interpretar datos |
| [Riesgos agrícolas MINAGRI](https://riesgosagricolas.minagri.gob.cl/) | Diagnóstico y riesgo agroclimático | Portal separado de la operación diaria |
| [Visor Chile Preparado de SENAPRED](https://www.senapred.cl/visor-chile-preparado/) | Exposición a incendios, volcanes y tsunami | Información de amenaza, no una orden de trabajo |
| [Visor Comunal de CONAF](https://www.conaf.cl/presentan-visor-comunal-para-fortalecer-la-prevencion-de-incendios-forestales/) | Planes comunales, riesgo e historial | Publicado el 2026-12-03; no reemplaza la acción predial |
| Canales locales | Radio, WhatsApp, llamadas, municipio | Información dispersa y sin trazabilidad |

La fragmentación no se resuelve duplicando los visores. Se resuelve con una capa que:

1. recibe una necesidad en el canal del usuario;
2. consulta las fuentes pertinentes y muestra su fecha;
3. prepara una acción;
4. pide confirmación humana;
5. ejecuta solo lo autorizado;
6. registra evidencia y estado.

## Escalera de ejecución

No toda “acción” tiene el mismo riesgo. Yunta debe declarar en qué nivel está.

| Nivel | Comportamiento | Ejemplo | Requisito |
|---|---|---|---|
| E0 · Informar | Resume fuentes | “Hay alerta y viento del norte” | Cita y fecha |
| E1 · Recomendar | Propone pasos | “Despeja el acceso y evita quemas” | Protocolo y límites |
| E2 · Preparar | Genera borrador, orden o mensaje | Pre-FAS, solicitud de cotización | Revisión humana |
| E3 · Ejecutar con confirmación | Envía a contactos preautorizados | Aviso a cuadrilla o vecinos | Consentimiento, identidad y registro |
| E4 · Autonomía restringida | Acción de bajo riesgo y alcance definido | Crear recordatorio, abrir orden | Regla explícita y reversibilidad |

**Nunca** en el MVP: llamar a servicios de emergencia, declarar una emergencia oficial, validar un
siniestro, contratar servicios o contactar vecinos sin consentimiento.

## Flujo de prevención con ejecución

**Usuario:** agricultor, parcelero o contratista en interfaz rural.

1. El usuario toca un tag NFC, abre la app y dicta o fotografía una señal.
2. Se captura ubicación, hora y contexto; si no hay red, queda en cola.
3. Al sincronizar, se consultan clima, focos satelitales y fuentes oficiales disponibles.
4. El agente separa hechos de inferencias y muestra una recomendación breve.
5. Si el usuario confirma, se crea una orden de mitigación y se avisa a contactos preautorizados.
6. Se adjunta evidencia y se cierra la orden.

**Acción final:** orden creada y contactos autorizados notificados; no un despacho oficial.

## Heurísticas y datos

La combinación conocida como “30-30-30” —temperatura alta, humedad baja y viento fuerte— puede usarse
como **señal de precaución**, pero no debe presentarse como norma oficial ni como predicción de
propagación. Un índice útil requiere combustible, pendiente, humedad del combustible, historial y
contexto local. En la demo debe aparecer como heurística explicada, no como veredicto.

NASA FIRMS ofrece anomalías térmicas cercanas al tiempo real con latencia variable. No confirma un
incendio ni el daño de un predio.

## Alertas a personas

- Solo a contactos que hayan aceptado recibirlas.
- Identificar quién envía, por qué y qué se espera.
- No usar voces clonadas sin consentimiento.
- Evitar exponer ubicación exacta a grupos abiertos.
- Permitir baja y registro de entrega.
- Tener un canal alternativo si falla la llamada.

## Country packs

La capa global aporta clima, satélites, visión y voz. La capa local define:

- fuentes de alerta y sus términos de uso;
- números de emergencia;
- normativa, seguros y ayudas;
- idioma, moneda, formatos y glosario;
- protocolo de derivación y límites.

Un `country_pack` no es solo un JSON: incluye validación, fuente, vigencia, responsable y pruebas.
Cambiar de país no debe implicar afirmar que existe una integración que no fue verificada.

## Implicación para la demo

El clímax debe ser una acción con efecto comprobable:

- una orden de mitigación creada y asignada;
- un expediente pre-FAS entregado y con acuse;
- una lista de trabajadores confirmada con aviso de “no viajes”;
- una cotización respondida y una orden registrada.

El mapa, si existe, acompaña la acción; no la reemplaza.
