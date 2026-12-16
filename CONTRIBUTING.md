# CONTRIBUTING — cómo trabajamos en Yunta

Yunta es un repositorio público de un equipo de cinco integrantes. La documentación es parte del
producto: una idea sin problema, evidencia y límites no está lista.

## Antes de empezar

1. Lee [`AGENTS.md`](AGENTS.md), [`docs/README.md`](docs/README.md) y el handoff del slug que
   corresponda. Puede haber varios trabajos activos; no asumas que hay uno solo.
2. Revisa issues y pull requests abiertos para no duplicar trabajo.
3. Usa una rama corta por unidad de trabajo, creada desde `develop`.
4. Configura tu identidad **solo en este clon**, con tu correo noreply de GitHub:

```bash
git config --local user.name "<tu-usuario>"
git config --local user.email "<id>+<tu-usuario>@users.noreply.github.com"
git config --local --get user.email
```

No cambies la configuración global ni publiques correos personales.

## Ramas y commits

| Tipo | Rama | Uso |
|---|---|---|
| Documentación | `docs/<tema>` | Investigación, decisiones, guías |
| Producto | `feat/<tema>` | Funcionalidad verificable |
| Corrección | `fix/<tema>` | Defectos o afirmaciones incorrectas |
| Mantención | `chore/<tema>` | Workflow, plantillas, configuración |

`develop` es la rama de integración del equipo. Integrar o publicar en ella (merge local y push)
requiere autorización explícita en el momento, además de verificación previa; la revisión es
recomendable, pero no obligatoria. `main` es la rama estable y solo se actualiza mediante pull request
revisado por otra persona y autorización explícita. El trabajo parte de `develop` en ramas cortas
locales; los hitos estables se promueven a `main`.

Commits en español, atómicos y con el formato:

```text
tipo(scope): descripción breve en imperativo
```

Ejemplos: `docs(competencia): agregar empleo estacional`, `fix(candidatos): corregir límite de FAS`.

## Pull requests

- Una unidad de trabajo por PR.
- Título y descripción explican problema, cambio y verificación.
- Incluye fuentes, fechas y límites cuando agrega investigación.
- Para integrar a `main`, un integrante distinto del autor revisa antes del merge. En `develop` la
  revisión es recomendable, pero la integración y el push requieren autorización explícita.
- No se integra un PR con placeholders, secretos, datos personales o enlaces rotos.
- No se hace merge solo porque la demo “se ve bien”: debe existir una verificación ejecutada.
- No se publican resultados, métricas o integraciones simuladas como reales.
- Antes de publicar un repositorio, demo o artefacto, ejecutar
  [`docs/guides/publicacion-segura.md`](docs/guides/publicacion-segura.md).

## Propiedad por área

| Área | Responsable |
|---|---|
| `docs/knowledge/investigacion-chile.md`, `docs/knowledge/candidatos.md` | Producto e investigación |
| `docs/knowledge/competencia.md`, fuentes y evaluación de agentes | Agentes y datos |
| Voz, SMS, llamada, WhatsApp y accesibilidad | Voz y canales |
| PWA, offline, almacenamiento local y sincronización | Frontend y offline |
| Contratos, pruebas end-to-end, demo y entrega | Integración y calidad |

El responsable revisa, pero no es dueño del conocimiento: cualquier integrante puede proponer
correcciones con evidencia.

## Datos y privacidad

No se suben a Git:

- nombres completos, RUT, teléfonos, correos personales o direcciones;
- audios, fotos o videos de personas identificables sin consentimiento;
- contratos, liquidaciones, formularios, datos bancarios o información de clientes;
- credenciales, tokens, claves o `.env`;
- extractos crudos de entrevistas.

Las entrevistas se resumen de forma agregada: rol, problema, cita anonimizada si hay consentimiento y
conclusión. El material original queda fuera del repositorio.

## Decisiones

Si un cambio modifica alcance, licencia, arquitectura, datos o promesa pública:

1. abre una propuesta breve;
2. registra alternativas y consecuencias en `docs/decisions/`;
3. pide revisión del equipo;
4. actualiza el handoff y `CHANGELOG.md` cuando corresponda.

## Reportes

- Errores documentales o enlaces rotos: issue público sin datos sensibles.
- Vulnerabilidades o filtración potencial: seguir [`SECURITY.md`](SECURITY.md), nunca abrir un issue
  con la información sensible.
- Conducta o conflicto interno: tratarlo en el canal privado del equipo, no en issues públicos.
