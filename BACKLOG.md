# BACKLOG — Yunta

Deuda, riesgos aceptados e ideas diferidas que no son una fase ni trabajo activo. No es un tablero de
tareas diarias.

## Deuda y riesgos aceptados

| ID | Ítem | Tipo | Responsable | Revisión | Límite o criterio de cierre | Estado |
|---|---|---|---|---|---|---|
| B-001 | Validar disponibilidad y clases de la marca Yunta | riesgo | Producto e investigación | 2026-12-12 | Consulta con Markip o buscador INAPI; registrar resultado y alternativa | abierto |
| B-002 | Validar dolor con los tres perfiles disponibles | investigación | Tomás (campo) y Matías (decisión) | 2026-12-06 | Al menos una conversación con empleador, trabajador y agricultor/INDAP, más respuestas elegibles de ambos formularios; conclusiones agregadas | abierto; selección archivada sin evidencia (ADR 0005) |
| B-003 | Confirmar fuentes y ofertas laborales vigentes | riesgo | Agentes y datos | 2026-12-19 | Revisar BNE/Empleo Agro y fuentes citadas; no usar cifras periodísticas sin fuente primaria | abierto |
| B-004 | Decidir stack solo después del flujo elegido | decisión | Integración y calidad | Antes de implementar el P0 | ADR con lenguaje, componentes, pruebas y despliegue | cerrado: ADR 0003 aceptado el 2026-12-06 |
| B-005 | Probar un adaptador de país sin hardcodear Chile | técnica | Agentes y datos | Durante el MVP de cuadrillas | Fixture de segundo país para moneda, idioma y fuentes | abierto |
| B-006 | Definir política de retención para audio y fotos | privacidad | Voz y canales | Antes de implementar captura real | Registro de consentimiento, retención, borrado y acceso | abierto |
| B-007 | Revisar legalidad y privacidad de prevalidar habilitación laboral | riesgo | Producto e investigación | Solo si se reincorpora la prevalidación | Opinión legal, regla igualitaria, sin fotos de documentos ni filtro por nacionalidad | diferido; fuera del MVP |
| B-008 | Probar NFC en el dispositivo y navegador de demo | técnica | Frontend y offline | Antes de incluir NFC en la demo | Tag, modo avión, contenido cacheado, tag desconocido y fallback | abierto |
| B-009 | Contrastar cifras de empleo con fuente primaria INE | investigación | Agentes y datos | 2026-12-12 | Dato primario o retiro de la afirmación | abierto |
| B-010 | Probar canal real de oferta, aceptación y cancelación | técnica | Voz y canales | 2026-12-06 | Dos teléfonos completan el ciclo; entrega y aceptación no se confunden | abierto; selección archivada sin evidencia (ADR 0005); cierre live coordinado con B-124 |
| B-011 | Validar las hipótesis comerciales del canvas | investigación | Producto e investigación | Después de B-002 | Cada hipótesis queda validada, refutada o pendiente con evidencia agregada; OMIL y gremios siguen siendo prospectos y no se inventan precios ni pilotos | abierto |
| B-012 | Revisar privacidad y sesgo de los formularios activos | privacidad | Gabriel y Tomás | Antes de difusión masiva | Sin correos, archivos ni identificadores; consentimiento y elegibilidad claros; respuestas fuera de Git y conclusiones agregadas | abierto |
| B-115 | Recorrer manualmente las 4 vistas del prototipo web en navegador | verificación | Frontend y offline | Antes de usar el prototipo en demo | Contratista, trabajador, terreno offline con recarga y zona futura revisados con teclado y en móvil; hallazgos registrados | abierto; prototipo archivado en mock |
| B-116 | Conectar `HttpYuntaApiClient` a los endpoints reales de dominio | técnica | Backend y frontend | Cuando `app/backend/` publique OpenAPI y rutas | Flujo E2E real con `VITE_API_MODE=http`, sin estado optimista ni sobrecupo; DTO reconciliados | abierto; OpenAPI disponible en `/openapi.json`, frontend aún en mock |
| B-117 | Verificar el build Docker de `app/backend` con el Core completo | verificación | Backend y despliegue | Antes de desplegar el Core fuera de local | Imagen compila y `/api/salud` responde con migraciones aplicadas; sin secretos en capas | abierto; solo se verificó el backend mínimo en Railway |
| B-118 | Revisar si C12 requiere CSRF al pasar a sesión por cookie | seguridad | Backend | Antes de usar cookies de sesión | Si la demo migra de `X-Demo-Access` a cookies, probar CSRF explícitamente | diferido; la demo actual no usa cookies |
| B-119 | Integrar el motor de optimización (`optimization/`) al Core | técnica | Backend y optimización | Solo con ADR de etapa aprobado | Contrato de snapshot, transacción, revalidación de capacidad y compromisos; convocatorias `OPTIMIZED_WAVES` requieren ADR complementario | diferido; slug `optimization-engine` archivado con BUILD verificado |
| B-120 | Integrar Smart Recovery F07 al flujo H2 del Core | técnica | Backend y recuperación | Solo con autorización de cambio en `services/recovery.py` | Adaptador sobre el read model de vacante, un intento activo, TTL y dead-letter definidos por el backend; pruebas de concurrencia y outbox | diferido; slug `smart-recovery-engine` archivado con BUILD verificado |
| B-121 | Simulación dinámica F15 con B0/B1/B2 y semillas reproducibles | investigación | Optimización y QA | Después de la demo del P0 | CLI aislada, parámetros explícitos, pares de réplicas e intervalos; resultados negativos o cero también se reportan; sin datos de terreno no se afirma calibración | abierto; motor y recuperación verificados, simulación no ejecutada |
| B-122 | Integrar F08/F14 What-If al Core con contrato transaccional | técnica | Backend y optimización | Solo con autorización de etapa | Snapshot consistente, persistencia de escenario, apply con hash/versión y revalidación; sin mutar cupos ni confirmar trabajadores | diferido; slug `what-if-descriptivo-economico` archivado con BUILD verificado |
| B-123 | Integrar `motor-confianza` al Core y ejecutar la verificación Croma | técnica | Backend y confianza | Solo con ADR de etapa aprobado | Adaptador transaccional de F09/F13/F10/F03 sobre los contratos del Core; prueba Croma autenticada con consulta normativa pública sin datos personales (B-107), revisión legal y alcance explícito | diferido; slug `motor-confianza` archivado con BUILD verificado |
| B-124 | Validar en vivo Voz y WhatsApp `es`/`ht` en Railway dev | verificación | Voz y canales | Junto con B-010 | Variables `WHATSAPP_WORKER_MAP`, `ELEVENLABS_*`, `WHATSAPP_*` y `DEMO_ACCESS_CODE` cargadas; eco escrito, audio y precisión de criollo probados con dos teléfonos; sin teléfonos en Git ni logs | abierto; slugs `channels-voice` y `whatsapp-core-e2e` archivados con integración en `develop` |

## Ideas diferidas

| ID | Idea | Motivo para diferir | Revisión |
|---|---|---|---|
| B-101 | Riego autónomo con hardware | Competencia fuerte y dependencia de sensores; solo con hardware disponible | Después de validación |
| B-102 | Pagos y escrow para empleo temporal | Alcance regulatorio y de confianza demasiado grande para el primer MVP | Después de demo |
| B-103 | Scoring de solvencia de empresas | Las fuentes públicas no permiten una conclusión integral ni segura | No continuar sin base legal y datos adecuados |
| B-104 | Evaluación bidireccional de contratistas y trabajadores | Requiere resolver efectos en el acceso al empleo, sesgo, privacidad, agregación y derechos de revisión; no cabe en el P0 | Solo después del MVP, con ADR nuevo, evaluación de impacto y revisión legal; sin prioridad automática ni índice público en la primera investigación |
| B-105 | Audio, transcripción y síntesis para ofertas y respuestas | P1: el P0 debe probar primero el canal real de texto; el audio agrega costo, latencia, retención y proveedores | Después de B-010 y de cerrar B-006; sin presentarlo como requisito ni como integración existente |
| B-106 | Lanzamiento, redes sociales y contenidos | No debe ampliar el MVP ni publicarse sin marca, demo y pitch estables | Después de `mvp-cuadrillas`, en un slug propio; requiere autorización de publicación, responsable y calendario |
| B-107 | Croma como fuente de evidencia legal | Su cobertura, términos, costo, privacidad y utilidad legal no están evaluados; no certifica ni reemplaza revisión humana | Antes de cualquier afirmación legal, después del ADR de stack; no bloquea el P0 |
| B-108 | Verificación real de identidad, documentos, visas y antecedentes | Implica datos sensibles, proveedores, discriminación, corrección y responsabilidad legal; un sello ficticio no verifica | Solo después de un ADR de confianza, revisión legal y prueba con fuentes autorizadas |
| B-109 | Back office de boletas, liquidaciones, facturas y trámites para contratistas | Requiere revisión tributaria y laboral, integración autorizada y responsabilidad sobre documentos | Después del MVP, con alcance funcional y legal separado |
| B-110 | Descubrimiento tipo *swipe* entre contratista y trabajador | No está demostrado que mejore la comprensión o el cierre de cupos; puede reforzar sesgos y frivolizar decisiones laborales | Después del flujo de cupos y de una prueba de necesidad; nunca antes de la aceptación explícita |
| B-111 | Ruta de financiamiento Startup Chile/Corfo | La mentoría recomienda explorarla con énfasis, pero no existe contacto, postulación ni compromiso | Después del MVP, con responsable, requisitos oficiales y calendario verificados |
| B-112 | Validar confianza como dolor y posible disposición de pago | Mercado y producto | Después de T0 | Casos concretos de contratistas y trabajadores, hechos verificables, disposición de pago y límites anti-discriminación; no construir sello, índice ni prioridad por historial |
| B-113 | Evaluar orientación de formalización y trámites con fuentes oficiales | Investigación y legal | Después del MVP | Fuente, fecha, jurisdicción y revisión humana; información citada, no asesoría automática ni promesa de aprobación. Separado de B-109 |
| B-114 | Evaluar expansión laboral transfronteriza | Riesgo y legal | Después de un piloto en Chile | Revisión migratoria y laboral por país, consentimiento y datos; no prometer visas, empleo ni integración pública. Distinto de B-005 |
