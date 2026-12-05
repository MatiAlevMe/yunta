# AGENTS.md — Yunta

Reglas para agentes que trabajan en este repositorio. **Este es el único archivo de instrucciones.**
Es un documento evergreen: no lleva estado, fechas de progreso, hashes ni pendientes. El estado vive
en los handoffs de los slugs activos, lo histórico en `CHANGELOG.md` y lo cerrado en `docs/archive/`.

## 0. Qué es este repositorio

Yunta es una base pública de investigación y experimentación para agentes de IA en industrias
esenciales y desatendidas. Todavía no contiene una aplicación ni un producto elegido.

No inventar arquitectura, datos, métricas, usuarios ni resultados. Si falta contexto, detenerse y
preguntar.

## 1. Reglas no negociables

| Regla | Detalle |
|---|---|
| **Fuente de verdad** | Los documentos versionados y, cuando exista, el código son la fuente; el chat no es estado. |
| **No inventar datos** | No completar hechos, métricas, fechas, resultados, tecnologías ni citas sin evidencia. |
| **Commits atómicos** | Un cambio verificable por commit. |
| **Push según rama** | `develop` y las ramas de trabajo admiten push verificado; push a `main`, publicar, crear repositorios o cambiar visibilidad requiere autorización explícita en el momento. |
| **Sin secretos** | No commitear `.env`, credenciales, tokens, claves, audios, capturas ni datos personales. |
| **Datos de usuarios** | Solo datos sintéticos, públicos o autorizados. Nombres, RUT, contactos y grabaciones quedan fuera de Git. |
| **Archivos ≤ 1000 líneas** | Si un documento o script supera el límite, se justifica y se divide por responsabilidad. |
| **Verificación real** | Distinguir lo ejecutado de lo asumido; no presentar simulaciones como integraciones reales. |
| **Preservar trabajo** | Investigar antes de borrar o sobrescribir archivos desconocidos. |
| **Herramientas interactivas** | Si una herramienta espera una passphrase, pedir al usuario que la ejecute o configure un token temporal; no intentar leer credenciales. |
| **Documentación actualizada** | El cambio y su documentación van en el mismo commit cuando corresponda. |

## 2. Stack y comandos

Esta base es documental. No hay aplicación, dependencias, instalación, build ni pruebas de software.

| Componente | Comando |
|---|---|
| Instalar | No aplica todavía |
| Desarrollo | No aplica todavía |
| Pruebas | No aplica todavía |
| Build | No aplica todavía |

No agregar un stack antes de que exista un ADR aprobado en `docs/decisions/`.

## 3. Documentación

```text
AGENTS.md              reglas para agentes
BACKLOG.md             deuda y riesgos aceptados
CHANGELOG.md           cambios publicados
CONTRIBUTING.md        colaboración humana
README.md              entrada humana
SECURITY.md            reporte y límites de seguridad
docs/
├── README.md          mapa documental
├── PROJECT_CONTEXT.md propósito y decisiones estables
├── ROADMAP.md         fases y criterios
├── decisions/         ADR y decisiones vigentes
├── knowledge/         investigación durable
├── guides/            validación, demo y procedimientos
├── plans/             especificaciones aprobadas
├── work/<slug>/       PLAN.md + HANDOFF.md de cada trabajo activo
├── templates/         plantillas de documentos
└── archive/           trabajo cerrado y congelado
```

Reglas:

1. Nada nuevo en la raíz de `docs/` salvo `README.md`, `PROJECT_CONTEXT.md` y `ROADMAP.md`.
2. `PLAN.md` y `HANDOFF.md` son los dos únicos archivos obligatorios de cada slug. Pueden coexistir
   varios slugs activos.
3. Las especificaciones aprobadas viven en `docs/plans/`.
4. Las decisiones con consecuencias duraderas viven en `docs/decisions/`.
5. La investigación reutilizable vive en `docs/knowledge/`; no duplicar la misma conclusión en varios documentos.
6. `docs/archive/` está congelado.
7. Slugs ASCII.
8. Sin datos personales innecesarios.
9. `PLAN.md` ≤300 líneas y `HANDOFF.md` ≤175; si no cabe, el trabajo son dos slugs.
10. Los documentos evergreen no enlazan slugs concretos de `work/`; esas rutas viven en `docs/README.md`.
11. Cada trabajo activo tiene un `HANDOFF.md` propio; ningún handoff representa a los demás ni existe
    un “slug activo único”. `docs/README.md` indexa todos.
12. Varios slugs pueden estar activos a la vez. Cada uno declara responsable de rol y alcance en
    `docs/README.md`; su rama vive en el `PLAN.md` o `HANDOFF.md` correspondiente. Si dos personas
    necesitan el mismo slug, lo dividen o coordinan antes de editar.

## 4. Flujo de trabajo

**Arranque de sesión:** leer este archivo y `docs/README.md`. Si se retoma trabajo, abrir el
`PLAN.md` y `HANDOFF.md` del slug correspondiente y contrastarlos con `git status` y `git log`. Hay
varios slug activos posibles: no asumir que el primero o el más reciente es el que corresponde.

1. **Planificar:** definir problema, alcance, fuera de alcance, tareas verificables y riesgos.
2. **Implementar:** una unidad verificable a la vez; no improvisar si el plan contradice los archivos.
3. **Verificar:** ejecutar la comprobación real y registrar el resultado, separando lo asumido.
4. **Handoff:** declarar estado, verificación, bloqueos, una siguiente acción manual y una de agente.
5. **Cerrar:** mover el slug a `docs/archive/`, registrar en `CHANGELOG.md` y actualizar índices.

### Decisiones y preguntas

Cuando haya dos o más caminos razonables, usar `question`, una pregunta por decisión, con la opción
recomendada primero. Si la decisión bloquea escritura, borrado o publicación, esperar la respuesta.
El handoff registra la decisión, no la pregunta abierta.

## 5. Git

- `main` es la rama estable y fuente pública de referencia. Está protegida: cambios mediante pull
  request revisado por otra persona y push solo con autorización explícita en el momento.
- `develop` es la rama de integración del equipo. Admite push directo sin aprobación previa y no exige
  revisión obligatoria. El force-push y el borrado están prohibidos, también para administradores.
- El trabajo se desarrolla en ramas cortas creadas desde `develop`. Los cambios verificados se
  integran a `develop`; los hitos estables se promueven a `main` mediante pull request.
- Ramas: `docs/<tema>`, `feat/<tema>`, `fix/<tema>` o `chore/<tema>`, en ASCII.
- Commits: `tipo(scope): descripción` en español y atómicos.
- Cada integrante configura su identidad local con su correo noreply de GitHub.
- No cambiar la configuración global de Git.
- No hacer force-push ni reescribir historial sin backup verificado y autorización explícita.
- Los agentes pueden hacer push a `develop` y a ramas de trabajo cuando el cambio está verificado y no
  contiene secretos ni datos personales. Push a `main`, publicación, cambio de visibilidad o acción
  sobre repositorios externos requiere autorización explícita.
- Al integrar en `develop`, actualizar el `HANDOFF.md` del slug tocado. Al promover a `main`, registrar
  el cambio en `CHANGELOG.md`.

## 6. Privacidad y seguridad

- Un repositorio público es legible por cualquiera y su historial conserva lo publicado.
- No commitear RUT, nombres completos, teléfonos, correos personales, direcciones, audios, fotos de
  personas, contratos, liquidaciones, datos bancarios ni información de clientes.
- Las entrevistas de validación se documentan como conclusiones agregadas y anónimas.
- No prometer afiliación con INDAP, CONAF, municipios, BNE u otra institución sin convenio verificable.
- No presentar datos satelitales, clima, IA o scraping como validación oficial.
- Reportar vulnerabilidades según `SECURITY.md`.

## 7. Puertas de aprobación

Requieren autorización explícita:

- Hacer push a `main` o publicar en el remoto estable.
- Cambiar la visibilidad de un repositorio.
- Tocar repositorios externos.
- Agregar dependencias, runtime, CI o servicios externos.
- Ejecutar migraciones u operaciones destructivas sobre datos.
- Borrar archivos del usuario.
- Reescribir historial o hacer force-push.
- Publicar nombres, imágenes o voces de integrantes o usuarios.

El push a `develop` y a ramas de trabajo no requiere una aprobación adicional, pero sí verificación y
cumplimiento de las reglas de privacidad.

## 8. Índice mínimo

| Documento | Para qué |
|---|---|
| `docs/PROJECT_CONTEXT.md` | propósito, arquitectura y decisiones estables |
| `docs/ROADMAP.md` | fases y criterios de cierre |
| `docs/README.md` | mapa de la documentación |
| `docs/work/<slug>/HANDOFF.md` | estado real y siguiente acción de cada trabajo activo |
| `CHANGELOG.md` | qué se publicó |
| `BACKLOG.md` | deuda y riesgos aceptados |

Este archivo no registra estado. No agregar fechas de progreso, hashes ni pendientes.
