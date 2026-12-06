# Yunta — contexto del proyecto

> Documento de entrada. El estado y la siguiente acción viven en el handoff de cada slug activo.

## Qué es

Yunta es una base pública de investigación y experimentación para construir agentes de IA que operen
en industrias esenciales y desatendidas. El objetivo es reducir trabajo operativo a personas que
trabajan en terreno, sin exigirles un computador, un dashboard o un teclado.

La dirección elegida para el primer MVP es **coordinación de cupos y recuperación de cuadrillas
agrícolas**, documentada en el [`ADR 0002`](decisions/0002-seleccion-coordinacion-cuadrillas.md). La
arquitectura, el stack y el despliegue del MVP están en el
[`ADR 0003`](decisions/0003-arquitectura-mvp-cuadrillas.md). El repositorio contiene un backend mínimo
y un motor matemático puro verificado con datos sintéticos. Todavía no existe validación con usuarios
ni un producto comercial.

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

### Estado de implementaciÃ³n verificado

`develop` contiene un backend FastAPI y una UI React/Vite funcionales. El Pasaporte Laboral y los
agentes Mistral estÃ¡n integrados con confirmaciÃ³n humana, Proof y evaluaciÃ³n bilateral. La UI expone
el Pasaporte al trabajador autenticado y una consulta restringida al contratista. La verificaciÃ³n local
actual es 148 pruebas backend, 65 pruebas de optimizaciÃ³n, typecheck y build web; los smoke live de
proveedores, Playwright independiente y Docker requieren un entorno autorizado.

El stack del MVP está fijado en el
[`ADR 0003`](decisions/0003-arquitectura-mvp-cuadrillas.md): Python 3.14 + FastAPI, React + Vite, SQLite,
WhatsApp Cloud API, PWA y Railway con respaldo Fly.io. La base sigue siendo documental salvo el backend
del MVP (`app/backend`) y el paquete matemático puro `optimization/`. El backend integra Pasaporte Laboral,
agentes Mistral fail-closed, Proof, evaluaciones, WhatsApp/Twilio y snapshots con disponibilidad recurrente.
El motor no usa HTTP, base de datos, OR-Tools ni proveedores externos. Su estado y pruebas viven en el archivo congelado
[`docs/archive/optimization-engine/HANDOFF.md`](archive/optimization-engine/HANDOFF.md).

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
3. **Alcance inicial.** Documentación y workflow; no hay scaffold ni producto antes de seleccionar el
   problema.
4. **Atribución.** Roles públicos; nombres solo con consentimiento.
5. **Offline.** Deben cubrirse dos escenarios: sin datos móviles y sin señal.
6. **Internacionalización.** Núcleo adaptable por país; la primera demo será chilena.
7. **Dirección elegida.** Coordinación de cupos y recuperación de cuadrillas agrícolas, con un
   contratista y su base existente; validación de usuarios y canal pendiente.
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
    ([`ADR 0009`](decisions/0009-etapa-confianza-verificacion-yunta-proof.md)).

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
