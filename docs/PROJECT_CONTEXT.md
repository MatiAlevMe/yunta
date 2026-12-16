# Yunta — contexto del proyecto

> Documento de entrada. El estado y la siguiente acción viven en el handoff de cada slug activo.

## Qué es

Yunta es un repositorio público de investigación, producto y experimentación para construir agentes de
IA que operen en industrias esenciales y desatendidas. El objetivo es reducir trabajo operativo a
personas que trabajan en terreno, sin exigirles un computador, un dashboard o un teclado.

La dirección elegida para el primer MVP es **coordinación de cupos y recuperación de cuadrillas
agrícolas**, documentada en el [`ADR 0002`](decisions/0002-seleccion-coordinacion-cuadrillas.md). La
arquitectura, el stack y el despliegue están en el
[`ADR 0003`](decisions/0003-arquitectura-mvp-cuadrillas.md). El repositorio contiene un backend
FastAPI y una web React funcionales, más un motor matemático puro verificado con datos sintéticos.
Todavía no existe validación con usuarios ni un producto comercial.

## Problema y usuarios

Los usuarios prioritarios son:

- trabajadores de temporada, choferes, técnicos, contratistas y pequeños productores;
- micro y pequeñas organizaciones sin back office;
- personas mayores o con baja alfabetización digital;
- equipos agrícolas, municipales o de asistencia técnica que operan con datos fragmentados.

El proyecto prioriza inclusión, operación sin conectividad confiable y acciones completas con una
persona responsable.

## Principios estables

1. **Canal primero.** Voz, audio, foto, SMS, llamada o NFC antes que un formulario de escritorio.
2. **Offline real.** Sin señal se captura localmente; sin datos móviles se consideran SMS o llamada.
3. **Ejecución declarada.** El agente informa, recomienda, prepara o ejecuta según un nivel explícito.
4. **Human-in-the-loop.** El agente prepara, recomienda y ejecuta acciones acotadas; no reemplaza una
   validación oficial, una decisión médica, legal o de seguridad.
5. **Procedencia visible.** Cada dato externo debe mostrar fuente, fecha y si está en vivo, cacheado o
   es sintético.
6. **Núcleo internacional.** Chile es el primer país, no una dependencia hardcodeada.
7. **Privacidad por diseño.** Datos mínimos, consentimiento y retención explícita.
8. **Demo honesta.** Una acción completa real vale más que varias promesas; una simulación debe
   identificarse como tal.

## Stack y arquitectura

### Arquitectura

- `app/backend`: Python 3.14 + FastAPI, SQLite con SQL explícito y migraciones versionadas, contratos
  Pydantic, outbox/jobs, canales y agentes.
- `app/web`: React 19 + Vite + TypeScript + Tailwind, pantallas por rol, cliente HTTP y cola offline.
- `optimization/`: motor matemático puro sobre snapshots inmutables; el backend conserva la autoridad
  operacional.
- `voice/`: integraciones de voz.
- Despliegue: Docker multi-stage y Railway con volumen persistente en `/data`.

El MVP integra Pasaporte Laboral, agentes Mistral fail-closed, Proof, evaluaciones bilaterales,
WhatsApp/Twilio, chat web y snapshots con disponibilidad recurrente. Las capacidades opcionales se
gobiernan por banderas y ADR. El estado puntual y la verificación viven en los handoffs y en
`CHANGELOG.md`; este documento no los duplica.

## Módulos documentales

| Módulo | Responsabilidad |
|---|---|
| `knowledge/` | Evidencia, competencia y requisitos reutilizables |
| `decisions/` | Decisiones con alternativas y consecuencias |
| `guides/` | Validación, demo y procedimientos repetibles |
| `plans/` | Especificaciones aprobadas |
| `work/` | Planes y handoffs de los slugs activos |
| `templates/` | Formatos para nuevos documentos |

## Decisiones vigentes

1. **Nombre y base pública.** El repositorio se llama Yunta y se publica en la cuenta
   `MatiAlevMe`; puede transferirse a una organización cuando exista.
2. **Licencia.** MIT para el contenido original. No se incorpora código AGPL de FireGuard sin una
   decisión y revisión específicas.
3. **Alcance inicial.** Coordinación de cupos y recuperación de cuadrillas agrícolas. El MVP está
   implementado y se mantiene como demo con datos sintéticos hasta la validación con usuarios.
4. **Atribución.** Roles públicos; nombres solo con consentimiento.
5. **Offline.** Deben cubrirse dos escenarios: sin datos móviles y sin señal.
6. **Internacionalización.** Núcleo adaptable por país; la primera demo será chilena.
7. **Dirección elegida.** Coordinación de cupos y recuperación de cuadrillas agrícolas, con un
   contratista y su base existente. El canal de texto se probó entre dos teléfonos; la validación con
   usuarios y la voz completa siguen pendientes.
8. **Otras propuestas del equipo.** AgroReserve, HarvestGuard, AgroRecovery, la capa de ejecución rural y
   NFC se conservan como investigación. AgroRecovery es el fallback de la dirección elegida.
9. **Alcance ampliado por etapas.** La visión funcional amplia se documenta como hoja de ruta en el slug
   `mvp-cuadrillas`, no como alcance comprometido. El P0 sigue congelado y cada etapa requiere autorización
   ([`ADR 0004`](decisions/0004-alcance-ampliado-por-etapas.md)).
10. **Motor matemático experimental.** `optimization/yunta_opt/` calcula propuestas potenciales sobre
    snapshots inmutables mediante una política lexicográfica, restricciones de capacidad, conflictos,
    recursos compartidos y compromisos fijos. El backend sigue siendo la autoridad operacional.
11. **Acceso a la demo.** Login con usuarios, contraseñas hasheadas y sesiones persistidas en SQLite,
    con cookie `HttpOnly`; no es autenticación de producción
    ([`ADR 0006`](decisions/0006-autenticacion-demo.md)).
12. **Etapa de confianza y Proof.** La confianza, verificación, Yunta Proof, evaluación bilateral y
    sincronización offline se implementan y prueban con datos sintéticos; los datos reales, la identidad
    de proveedor y la consulta normativa live siguen bajo puerta
    ([`ADR 0010`](decisions/0010-etapa-confianza-verificacion-yunta-proof.md)).

## Dónde vive el estado

| Qué | Dónde |
|---|---|
| Estado, verificación y siguiente acción | Handoffs de los slugs activos en `docs/work/<slug>/HANDOFF.md` |
| Alcance y tareas de cada slug activo | `PLAN.md` del slug correspondiente en `docs/work/<slug>/` |
| Qué se publicó | `CHANGELOG.md` |
| Deuda y riesgos aceptados | `BACKLOG.md` |
| Fases | `docs/ROADMAP.md` |
| Decisiones con consecuencias | `docs/decisions/` |

## Fuera de alcance por ahora

- Elegir una idea por intuición sin validación.
- Implementar funcionalidades antes de definir un flujo E2E.
- Presentar datos públicos como validación oficial.
- Publicar datos personales, audios, imágenes o información de clientes.
- Declarar afiliación con instituciones sin convenio verificable.

Este documento describe lo estable. No lleva estado, fechas de progreso ni pendientes.
