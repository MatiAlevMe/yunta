# PLAN — seleccion-proyecto

> Máximo ~300 líneas. El estado y la siguiente acción viven en `HANDOFF.md`.

**Slug:** `seleccion-proyecto` · **Actualizado:** `2026-12-05`
**Repositorio:** `yunta` (documentación) · **Rama/base:** `develop`

## Objetivo

Elegir una sola dirección de producto para Track 4, sustentada en evidencia pública y conversaciones
con usuarios reales, con un flujo E2E demostrable, offline en dos escenarios y un núcleo internacional.

## Alcance

**Dentro:**

- Comparar ocho candidatos y su competencia.
- Validar dolor y canal con empleadores, trabajadores y agricultores/INDAP.
- Probar fuentes y canales críticos con pruebas de humo.
- Elegir una dirección y un fallback mediante ADR.
- Especificar el MVP elegido y sus límites.

**Fuera:**

- Implementar la aplicación antes de la decisión.
- Elegir stack por preferencia sin relación con el flujo.
- Prometer integraciones institucionales no verificadas.
- Publicar datos personales o material crudo de entrevistas.
- Presentar simulación como integración real.

## Contexto que hay que leer

- Reglas: `AGENTS.md`
- Contexto: `docs/PROJECT_CONTEXT.md`
- Fases: `docs/ROADMAP.md`
- Mapa: `docs/README.md`
- Track y rúbrica: `docs/knowledge/track-4.md`
- Propuesta de coordinación de cuadrillas: `docs/knowledge/coordinacion-cuadrillas.md`
- Evidencia: `docs/knowledge/investigacion-chile.md`
- Candidatos: `docs/knowledge/candidatos.md`
- Competencia: `docs/knowledge/competencia.md`
- FireGuard: `docs/knowledge/fireguard.md`
- Offline: `docs/knowledge/offline-internacional.md`
- Validación: `docs/guides/validacion-usuarios.md`
- Demo: `docs/guides/demo.md`

## Contexto técnico

| Hecho | Evidencia |
|---|---|
| La base es documental, sin aplicación | `AGENTS.md` §2 |
| No hay stack aprobado | `docs/PROJECT_CONTEXT.md` |
| FireGuard es AGPL y no se incorpora | `docs/decisions/0001-base-publica.md` |
| La licencia de Yunta es MIT | `LICENSE` |
| Hay tres perfiles de validación disponibles | Respuesta del usuario, 2026-12-05 |
| Offline cubre sin datos y sin señal | `docs/knowledge/offline-internacional.md` |

## Decisiones cerradas

1. Nombre Yunta y cuenta `MatiAlevMe`.
2. Licencia MIT, sin código FireGuard.
3. Base documental, sin scaffold de aplicación.
4. Atribución por roles; nombres solo con consentimiento.
5. Comparación abierta; no hay producto elegido.
6. Cualquier MVP se limita a un corte vertical; no se implementa el blueprint completo.
7. Si se evalúa empleo por WhatsApp, se declara que requiere datos y no cubre L1 ni el escenario sin
   señal.
8. Croma se usa para evidencia citada; no certifica ni valida contratistas.

## Decisiones abiertas

- Problema y candidato ganador, incluida la variante de coordinación de cuadrillas.
- Usuario primario y acción final.
- Stack, canales e integraciones.
- Modelo de datos y estrategia de sincronización.
- Licencia de futuros componentes o assets de terceros.
- Nombre del producto y relación con Yunta; disponibilidad de marca.

## Tareas

### T1 · Publicar la base documental

- **Qué:** repositorio público con investigación, workflow y límites.
- **Cómo:** README, reglas, conocimiento, guías, plantillas y ADR inicial.
- **Criterio de aceptación:** otra persona entiende el proyecto y cómo colaborar sin contexto de chat.
- **Verificación:** enlaces relativos, placeholders, datos personales, secretos y `git diff --check`.

### T2 · Validar con usuarios

- **Qué:** conversaciones breves con los tres perfiles disponibles.
- **Cómo:** `docs/guides/validacion-usuarios.md`; registro anónimo fuera de Git.
- **Criterio de aceptación:** al menos una conversación por perfil, o limitación registrada.
- **Verificación:** existe una conclusión agregada por perfil y no hay datos personales en el repo.

### T3 · Pruebas de humo de fuentes y canales

- **Qué:** comprobar qué fuentes y canales están disponibles de verdad.
- **Cómo:** prueba mínima de FIRMS/clima, un dataset público, un SMS o llamada de prueba, una captura
  offline en navegador y NFC si el dispositivo lo soporta.
- **Criterio de aceptación:** cada fuente queda como disponible, limitada o descartada.
- **Verificación:** fecha, resultado, costo si aplica y fallback registrados.

### T4 · Evaluar la hipótesis de coordinación de cuadrillas

- **Qué:** evaluar la propuesta de empleo estacional sin cerrar la comparación de las ocho direcciones.
- **Cómo:** usar `docs/knowledge/coordinacion-cuadrillas.md`; contrastar la competencia actualizada,
  validar el flujo de reservas con usuarios y probar el canal elegido.
- **Criterio de aceptación:** problema, usuario, flujo E2E, acción final, corte vertical, límite de
  WhatsApp y evidencia quedan explícitos; no se afirma verificación oficial ni piloto.
- **Verificación:** conclusión agregada por perfil, competencia con fuente y fecha, canal clasificado y
  revisión legal/privacidad identificada.

### T5 · Decidir dirección y fallback

- **Qué:** seleccionar un candidato con evidencia, incluida la variante evaluada en T4 si corresponde.
- **Cómo:** actualizar matriz, escribir ADR y registrar descartes.
- **Criterio de aceptación:** usuario, problema, flujo E2E, acción final, datos y límites explícitos.
- **Verificación:** el ADR explica por qué gana y por qué no los demás; no usa métricas inventadas.

### T6 · Especificar el MVP

- **Qué:** convertir la dirección elegida en una spec ejecutable.
- **Cómo:** `docs/plans/` con alcance, arquitectura candidata, pruebas y demo.
- **Criterio de aceptación:** una persona puede implementar sin reabrir la selección; el alcance es un
  corte vertical y no el blueprint completo.
- **Verificación:** cada requisito tiene criterio de aceptación y plan de contingencia.

## Riesgos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Se elige por entusiasmo y no por evidencia | Producto sin usuario | Entrevistas y puertas de decisión |
| El flujo no cabe en el tiempo | Demo incompleta | Un solo recorrido de 3–5 pasos |
| Se intenta el blueprint completo en el MVP | Nada termina de punta a punta | Corte vertical: dos faenas, 8–10 personas y una contingencia |
| WhatsApp se presenta como offline | Promesa falsa | Declarar que requiere datos; no afirmar L1 ni operación sin señal |
| Se promete “contratista verificado” | Riesgo legal y de confianza | Croma solo como evidencia citada; revisión legal antes de cualquier sello |
| El nombre base y el producto se confunden | Marca y comunicación inconsistentes | Mantener Yunta como base hasta decidir nombre y relación |
| No hay datos u ofertas reales | Demo simulada | Fixtures marcados y al menos una fuente real |
| Se promete una integración oficial | Pérdida de credibilidad | Handoff humano y límites visibles |
| Offline solo decorativo | Falla la rúbrica técnica | Prueba en modo avión y reconexión |
| Se copia código AGPL | Conflicto de licencia | Clean-room; revisar antes de incorporar |
| Marca Yunta no disponible | Riesgo legal | Consulta INAPI/Markip antes de publicar marca |
| Datos personales en Git | Privacidad | Datos sintéticos, revisión y `.gitignore` |

## Registro

Los hallazgos relevantes se incorporan a `docs/knowledge/`; la historia de lo publicado vive en
`CHANGELOG.md`. Este plan no acumula una bitácora de sesiones.
