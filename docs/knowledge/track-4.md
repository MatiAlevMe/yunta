# Track 04 — Industrias Olvidadas y rúbrica

> Documento canónico del track elegido para la hackathon y de la rúbrica que orienta la selección.
> Es una transcripción de las láminas aportadas por el equipo el 2026-12-05. No se encontró una página
> pública independiente que permita verificar todos sus términos; si la organización los actualiza,
> prevalece su fuente.

## Track elegido

**Track 04 — Industrias Olvidadas.**

> “Los sectores que mueven el país todavía operan como en 1998. Construye software o agentes de IA
> para cambiarle la vida a quien hace el trabajo duro.”

El track no elige una industria ni un producto. Yunta comparó ocho direcciones y eligió coordinación de
empleo estacional como corte inicial, con validación de usuarios pendiente y AgroRecovery como fallback;
la decisión vive en [`../decisions/0002-seleccion-coordinacion-cuadrillas.md`](../decisions/0002-seleccion-coordinacion-cuadrillas.md).

## Seis focos del track

| Foco | Qué propone | Lectura para Yunta |
|---|---|---|
| Agentes de principio a fin | Operan sistemas viejos, llaman proveedores y resuelven despachos | El flujo debe terminar en una acción verificable, no en una recomendación o un chat |
| Sin computador ni teclado | Voz, radio o WhatsApp para choferes, técnicos, agro, salud y obra | Priorizar el canal que el usuario ya usa y probar un fallback sin datos |
| Ojos en el mundo físico | Cámaras, sensores y audio que anticipan fallas, plagas o accidentes | La foto, el audio o el sensor aportan evidencia; no confirman por sí solos un diagnóstico |
| Superpoderes al chico | Operación de multinacional para talleres, campos y clínicas chicas | Diseñar para organizaciones sin back office, no para una gran operación que ya tiene software |
| Cuellos de botella críticos | Salud, puertos, aduanas, minería, energía y mantención industrial | La agricultura y la mantención son las entradas actuales; las demás requieren experto y acceso |
| Apuestas ambiciosas | Software y agentes que muevan industrias que la tecnología olvidó | La ambición debe caber en un flujo demostrable y no depender de integraciones inventadas |

Estos focos son criterios de encaje, no una lista de funcionalidades obligatorias. Un MVP puede abordar
uno con profundidad sin fingir que cubre los seis.

## Rúbrica de evaluación

| Criterio | Peso | Pregunta orientadora |
|---|---:|---|
| Impacto | 35% | ¿Cuánto mejoraría la vida de las personas si este proyecto prospera? |
| Creatividad | 25% | ¿La solución es novedosa, significativamente mejor o una copia de herramientas que ya existen? |
| Funcionalidad | 25% | ¿El flujo principal funciona de principio a fin, o se queda solo en promesas en una presentación? |
| Complejidad técnica | 15% | ¿Es solo una capa superficial sobre algo existente o representa la implementación de un sistema real? |

Los pesos suman 100%. La escala usada en [`candidatos.md`](candidatos.md) es una hipótesis de trabajo:
convierte una nota de 1–5 por criterio a 100 puntos. No es una medición de impacto ni una validación
de usuarios.

## Cómo usar la rúbrica

### Impacto — 35%

La evidencia debe mostrar:

- un usuario y un trabajo concretos;
- un problema frecuente o costoso, descrito con una secuencia real;
- una consecuencia de no resolverlo;
- una acción final que reduzca trabajo, pérdida o riesgo.

Una historia inventada, una intención futura o una cifra de marketing no son evidencia de impacto.

### Creatividad — 25%

La propuesta debe explicar por qué no es:

- otro portal de ofertas;
- otro visor de mapas;
- otro dashboard;
- otro chat general;
- una envoltura delgada sobre una API existente.

La diferencia debe estar en el problema, el canal, el flujo o la acción final; no en afirmar que usa IA.

### Funcionalidad — 25%

La demo debe mostrar:

- un recorrido de tres a cinco pasos;
- entrada real por el canal elegido;
- una acción final con efecto comprobable;
- operación sin conexión cuando se promete;
- fallback y límites visibles.

Una presentación con pantallas conectadas no reemplaza un flujo ejecutado.

### Complejidad técnica — 15%

La implementación debe representar un sistema real y acotado:

- datos con procedencia;
- permisos y estados;
- manejo de errores;
- una prueba de punta a punta;
- una decisión arquitectónica documentada.

La complejidad no se demuestra acumulando servicios ni modelos. Una capa superficial sobre algo
existente no sube el puntaje.

## Implicaciones para la selección

1. La rúbrica ordena la comparación, pero no elige por sí sola.
2. Un candidato con dolor no validado debe bajar aunque tenga buen puntaje teórico.
3. Una demo sin acción final no cumple “funcionalidad”, aunque la interfaz se vea completa.
4. Un mapa, un chat o un dashboard no cumplen “creatividad” por sí mismos.
5. La integración oficial inexistente no se compensa con una simulación presentada como real.
6. La validación con usuarios y las pruebas de canal prevalecen sobre el puntaje de escritorio.

## Relación con otros documentos

- [`candidatos.md`](candidatos.md): ocho direcciones y aplicación de la rúbrica.
- [`investigacion-chile.md`](investigacion-chile.md): evidencia pública y límites.
- [`competencia.md`](competencia.md): competidores y sustitutos reales.
- [`../guides/demo.md`](../guides/demo.md): evidencia observable para la demo.
- [`../archive/seleccion-proyecto/PLAN.md`](../archive/seleccion-proyecto/PLAN.md): proceso de validación y
  selección.
