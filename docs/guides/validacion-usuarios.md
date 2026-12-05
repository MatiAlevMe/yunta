# Validación con usuarios

> Guía para conversaciones breves que reduzcan la incertidumbre antes de elegir una idea. No es una
> investigación académica ni reemplaza una evaluación de impacto.

## Objetivo

Confirmar o descartar:

- que el problema ocurre con frecuencia y tiene costo real;
- qué canal usa hoy la persona y cuál evitaría;
- qué acción final le ahorraría trabajo;
- qué datos se pueden obtener sin exponer privacidad;
- qué restricciones de conectividad, alfabetización o confianza existen.

## Perfiles disponibles

1. **Empleador agrícola:** fundo, packing, contratista u OMIL.
2. **Trabajador de temporada:** persona que haya buscado o realizado trabajo agrícola.
3. **Agricultor o referente INDAP:** productor, técnico PRODE­SAL/PDTI o municipio rural.

Ideal: al menos una conversación por perfil antes de decidir. Si no se consigue, registrar la
limitación y no presentar la idea como validada.

## Antes de conversar

- Pedir consentimiento para usar la conversación de forma anónima.
- Explicar que no se vende nada ni se solicita dinero.
- No pedir RUT, dirección exacta, contraseñas ni documentos.
- No grabar audio o video sin autorización explícita.
- Si se graba, definir almacenamiento fuera de Git y borrado.
- No prometer empleo, ayuda, pago, integración oficial ni resultados.

## Guion común

1. “Cuéntame la última vez que tuviste este problema.”
2. “¿Qué hiciste primero, paso por paso?”
3. “¿Cuánto tiempo, dinero o riesgo te costó?”
4. “¿Qué fue lo más frustrante?”
5. “¿Cómo lo resuelves hoy y por qué no usas otra cosa?”
6. “¿Qué pasa si no tienes señal o datos?”
7. “¿Quién más participa y quién decide?”
8. “Si esto existiera, ¿qué tendría que pasar para que lo uses?”
9. “¿Qué te haría desconfiar o abandonarlo?”
10. “¿Puedo mostrarte un boceto y me dices qué entiendes?”

Evitar preguntas hipotéticas del tipo “¿usarías una app?” sin pedir una historia concreta.

## Preguntas por perfil

### Empleador agrícola

- ¿Cuántas personas necesitas en el peak y con cuánta anticipación?
- ¿Cómo consigues y confirmas trabajadores?
- ¿Cuántas llamadas o mensajes requiere una jornada?
- ¿Qué causa inasistencia, atraso o abandono?
- ¿Cómo organizas transporte, herramientas y pago?
- ¿Qué pasa cuando llega más gente que cupos y cómo avisas que no viajen?
- ¿Cómo reasignas cuando alguien cancela?
- ¿Qué datos del trabajador necesitas y cuáles no?
- ¿Qué canal usas en terreno?

### Trabajador de temporada

- ¿Cómo encontraste tu última pega?
- ¿Qué te dijeron y qué faltó saber antes de aceptar?
- ¿Cómo confirmaste y cómo supiste dónde llegar?
- ¿Has viajado sin que hubiera cupo? ¿Cómo podrías evitarlo?
- ¿Usas smartphone, SMS o llamadas? ¿Tu teléfono lee NFC?
- ¿Qué haces cuando no hay datos o señal?
- ¿Qué te hizo desconfiar de una oferta?
- ¿Qué documentos o datos no entregarías a una app?
- ¿Qué necesitas para reclamar o demostrar que trabajaste?

### Agricultor o INDAP

- ¿Qué ocurre desde el evento hasta que se levanta la FAS?
- ¿Qué evidencia se pierde o se repite?
- ¿Cómo se enteran las personas de las ayudas y plazos?
- ¿Qué portal o sistema público usas hoy: AGROMET, Riesgos Agrícolas, SENAPRED, Visor CONAF u otro?
- ¿Quién valida y qué decisión no puede tomar un sistema?
- ¿Qué canal funciona sin señal?
- ¿Qué información no se puede publicar?
- ¿Cómo se consulta el estado de un caso?
- ¿Qué parte del trabajo administrativo es más lenta?

## Cómo registrar

No guardar transcripciones crudas en el repositorio. Usar una ficha por conversación fuera de Git:

```text
Perfil:
Fecha:
Problema observado:
Secuencia actual:
Costo o riesgo:
Canal:
Restricciones:
Cita anonimizada (opcional, con consentimiento):
Confianza:
```

En Git solo se incorporan conteos y conclusiones agregadas.

## Criterios de evidencia

| Señal | Interpretación |
|---|---|
| Relato concreto, reciente y con costo | Evidencia fuerte |
| Varias personas describen la misma secuencia | Patrón a validar |
| Solo opinión o intención futura | Evidencia débil |
| El usuario ya paga o improvisa una solución | Dolor real |
| El problema se resuelve fácil por teléfono | La idea aporta poco |
| La acción final requiere una autoridad | Diseñar handoff humano |

## Después de las entrevistas

1. Actualizar el plan del slug con hallazgos, sin datos personales.
2. Ajustar la matriz de candidatos.
3. Elegir una dirección y un fallback mediante un ADR.
4. Especificar solo el MVP elegido.
5. Registrar qué se descartó y por qué.
