# ROADMAP — Yunta

> Fases y orden de trabajo. Lo futuro no es un requisito comprometido. Este documento no marca
> progreso: el estado vive en el handoff y lo publicado en `CHANGELOG.md`.

## Fase 0 — Base abierta

- Reglas, mapa documental, contexto y roadmap.
- Investigación de Chile y competencia.
- Ocho candidatos y requisitos transversales.
- Guiones de validación y demo.
- Workflow con planes, handoffs y decisiones.
- Patrones de procesamiento documental y agentes confiables.

**Criterio de cierre:** una persona nueva entiende qué se investiga, qué no está decidido y cómo
colaborar sin reconstruir contexto.

## Fase 1 — Validación y selección

- Entrevistar al menos a un empleador, un trabajador y un agricultor o referente de INDAP.
- Contrastar dolor, canal, disposición y restricciones reales.
- Ejecutar pruebas de humo de fuentes y canales necesarios.
- Probar NFC solo si el dispositivo de demo lo soporta y existe fallback.
- Revisar legal y privacidad de cualquier prevalidación laboral sensible.
- Puntuar las alternativas con evidencia, no solo con la rúbrica teórica.
- Elegir una dirección y un fallback.

**Criterio de cierre:** existe una decisión registrada con usuario, problema, flujo E2E, límites,
datos disponibles y razón para descartar las demás.

Cerrar una fase sin cumplir su criterio exige un ADR que registre la deuda, el riesgo aceptado y dónde
se sigue trabajando. Sin ese registro, la fase permanece abierta.

## Fase 2 — MVP de coordinación de cupos

- Recorrido de dos faenas: oferta, aceptación, lista de espera, no viaje y recuperación.
- Integración del motor mediante un contrato aprobado con el Core, revalidando snapshot, capacidad y
  compromisos dentro de la transacción.
- Captura offline con sincronización idempotente.
- Canal principal y un fallback sin datos.
- Datos de demo sintéticos y fuentes reales con procedencia.
- Arquitectura, seguridad y límites documentados.

**Criterio de cierre:** una persona externa puede ejecutar el flujo con instrucciones y observar una
acción final verificable, incluso al perder conectividad.

Una fase puede estar construida y no cerrada: el cierre exige que el recorrido externo, el canal
declarado y las pruebas obligatorias estén verificados. El estado de cada uno vive en el handoff del slug
correspondiente, no en este documento.

## Fase 3 — Piloto asistido

- Probar con usuarios reales y consentimiento.
- Medir tiempo, errores, entrega y recuperación.
- Revisar accesibilidad, privacidad y riesgos.
- Ajustar o detener el proyecto según evidencia.

**Criterio de cierre:** existe evidencia de utilidad con usuarios, no solo una demo frente a jurado.

## Fase 4 — Futuro no comprometido

- Adaptador de un segundo país.
- Más industrias o fuentes.
- Automatizaciones y operación.
- Cualquier integración institucional.

**Criterio de cierre:** cada idea tiene dueño, problema, alcance y criterio antes de comprometerse.

## Fuera de alcance por ahora

- Agregar un stack antes de elegir el problema.
- Construir varios flujos en paralelo.
- Prometer pagos, contratos, diagnóstico o despacho oficial sin integración y validación.
- Publicar datos sensibles.

## Estado de implementaciÃ³n en `develop`

El backend y frontend del MVP ya incluyen coordinaciÃ³n, canales configurables, Proof, agentes
estructurados y Pasaporte Laboral. La implementaciÃ³n estÃ¡ cubierta por 148 pruebas backend, 65 pruebas
del paquete de optimizaciÃ³n, typecheck y build web. Esto no cierra la fase: siguen siendo necesarias
validaciÃ³n con usuarios, smoke live de proveedores, Playwright independiente y despliegue verificado.
- Reescribir historial sin backup y autorización.
