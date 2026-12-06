# Yunta

Base abierta de investigación y experimentación para construir agentes de IA que operen en las
industrias que sostienen al país: agricultura, transporte, mantención, energía, construcción y
servicios rurales.

> **Yunta ya tiene un MVP funcional en `develop`, pero todavía no es un producto validado con usuarios.** El
> primer MVP será coordinación de cupos y recuperación de cuadrillas agrícolas. Existe un motor matemático
> experimental aislado para propuestas sobre datos sintéticos. Antes de escribir código
> de producto se validan usuario, canal y alcance; la decisión y sus límites viven en el
> [`ADR 0002`](docs/decisions/0002-seleccion-coordinacion-cuadrillas.md).

El nombre alude a la yunta de tracción: dos fuerzas que trabajan coordinadas. Aquí representa la
colaboración entre quienes hacen el trabajo duro y los agentes que deben quitarles carga operativa,
no reemplazarlos.

## Problema

Muchas industrias críticas siguen operando con llamadas, cuadernos, WhatsApp y sistemas heredados.
Quienes hacen el trabajo están manejando, en faena, en un predio o sin señal, y no pueden detenerse a
usar un dashboard o un teclado. Al mismo tiempo, las decisiones sobre ayudas, empleo, mantención,
compras y prevención dependen de datos fragmentados.

Yunta investiga una interfaz distinta:

- voz, audio, foto, WhatsApp y tags NFC antes que formularios;
- operación sin datos móviles y captura local cuando no hay señal;
- acciones completas con una persona responsable, no recomendaciones sueltas;
- datos públicos o autorizados, con fuente, fecha y límites visibles;
- un núcleo adaptable a otros países, sin hardcodear trámites de Chile.

## Qué contiene esta base

- Investigación de problemas y evidencia pública de Chile.
- Track 04 — Industrias Olvidadas, sus focos y la rúbrica de evaluación.
- Ocho direcciones de producto comparadas con la rúbrica del track.
- Análisis de competencia y sustitutos reales.
- Requisitos transversales de offline, inclusión e internacionalización.
- Patrones de procesamiento documental con revisión humana y de agentes confiables.
- Motor matemático experimental en `optimization/` con pruebas sintéticas y objetivos lexicográficos.
- Guiones para validar con empleadores, trabajadores y agricultores.
- Un marco de demo honesto y verificable.
- Workflow documental con planes, handoffs, decisiones y plantillas.

## Dirección elegida y alternativas

El MVP elegido es **coordinación de empleo estacional**:

> Confirmar quién tiene cupo antes de viajar, impedir dobles compromisos entre faenas y recuperar una
> vacante cuando alguien cancela.

AgroRecovery queda como fallback. Las otras direcciones se conservan como comparación:

| Dirección | Workflow principal |
|---|---|
| **Empleo estacional — elegida** | Oferta por canal real → cupos y lista de espera → cancelación y reemplazo |
| Recuperación agrícola / AgroRecovery — fallback | Audio/foto offline → expediente de daño → recuperación priorizada |
| Prevención con ejecución | Señal en terreno → orden de mitigación → evidencia de cierre |
| HarvestGuard | Amenaza con anticipación → prioridad de cosecha → recursos confirmados |
| AgroReserve | Recurso compartido → match explicable → reserva y devolución |
| Mantención y repuestos | Foto/audio de falla → diagnóstico acotado → cotización y orden |
| Comercialización colectiva | Producción por voz → lote agregado → comprador y despacho |
| Abastecimiento en ruta | Necesidad por voz → requerimiento → cotizaciones → orden |

La comparación y sus límites viven en [`docs/knowledge/candidatos.md`](docs/knowledge/candidatos.md).
La decisión, la definición del MVP y sus puertas están en el
[`ADR 0002`](docs/decisions/0002-seleccion-coordinacion-cuadrillas.md) y en la
[`especificación del MVP`](docs/plans/2026-12-05-mvp-cuadrillas.md).
La hipótesis de coordinación de cuadrillas y sus límites están en
[`docs/knowledge/coordinacion-cuadrillas.md`](docs/knowledge/coordinacion-cuadrillas.md).
La tesis de ejecución está en [`docs/knowledge/ejecucion-rural.md`](docs/knowledge/ejecucion-rural.md)
y los ejemplos físicos con NFC en [`docs/knowledge/nfc-campo.md`](docs/knowledge/nfc-campo.md).

## Estado actual verificable

El MVP funcional en `develop` incluye Pasaporte Laboral, agentes Mistral estructurados, Proof, evaluaciÃ³n
bilateral, disponibilidad recurrente y consulta por rol. Las pruebas locales estÃ¡n documentadas en el
handoff del slug `worker-intelligence-passport`; no se presentan integraciones live sin credenciales.

## Equipo

**Equipo Track 4, cinco integrantes.** La atribución pública se mantiene por roles para no exponer
datos personales sin consentimiento.

| Rol | Responsabilidad |
|---|---|
| Producto e investigación | Problema, usuarios, evidencia, alcance y pitch |
| Agentes y datos | Herramientas, fuentes, evaluación y trazabilidad |
| Voz y canales | Audio, SMS, llamada, WhatsApp y accesibilidad |
| Frontend y offline | PWA, captura local, sincronización y experiencia de terreno |
| Integración y calidad | Contratos, revisión, pruebas end-to-end, demo y entrega |

Los nombres y perfiles se incorporarán solo si cada integrante autoriza su publicación.

## Cómo colaborar

Lee [`CONTRIBUTING.md`](CONTRIBUTING.md) y [`AGENTS.md`](AGENTS.md). El trabajo avanza mediante ramas
cortas: `develop` integra cambios verificados y `main` recibe pull requests revisados. No se publican
datos personales, credenciales, grabaciones, RUT, contactos ni información de usuarios reales.

## Documentación

- [`docs/README.md`](docs/README.md): mapa documental.
- [`docs/PROJECT_CONTEXT.md`](docs/PROJECT_CONTEXT.md): propósito, límites y decisiones estables.
- [`docs/ROADMAP.md`](docs/ROADMAP.md): fases y criterios de cierre.
- [`docs/knowledge/`](docs/knowledge/): investigación reutilizable.
- [`docs/decisions/`](docs/decisions/): decisiones con contexto y consecuencias.
- [`docs/guides/`](docs/guides/): validación, demo y operación.
- [`CHANGELOG.md`](CHANGELOG.md): cambios publicados.
- [`BACKLOG.md`](BACKLOG.md): deuda, riesgos aceptados e ideas diferidas.

## Licencia

MIT. Ver [`LICENSE`](LICENSE) y [`NOTICE.md`](NOTICE.md). La licencia cubre el contenido original de
Yunta; las fuentes enlazadas conservan sus propios términos y licencias.

## English summary

Yunta is an open research base for AI agents that support workers in essential, underserved
industries. It compares eight product directions, documents public evidence from Chile, defines
offline-first and international-by-design requirements, and provides a human-in-the-loop workflow for
selecting and testing one end-to-end use case. The selected MVP direction is seasonal-work crew
coordination: confirming a slot before travel, preventing conflicting commitments and backfilling a
cancellation. It is not yet a product, and user validation is still pending.
