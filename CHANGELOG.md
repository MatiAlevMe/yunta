# Changelog

Registra cambios publicados o pendientes de publicación. No es un tablero de trabajo: el estado vive
en el handoff del slug activo y lo histórico en este archivo.

## Publicado — 2026-12-05 · patrones documentales

### Added

- `docs/knowledge/procesamiento-documental.md`: ingesta, procedencia por campo, estados, revisión
  guiada, persistencia, entrega y pruebas.
- `docs/knowledge/agentes-confiables.md`: alcance de datos, modos, costo, observabilidad, degradación,
  fuentes, alertas y evaluación.
- `docs/guides/publicacion-segura.md`: puerta final de licencia, privacidad, secretos, promesas y
  reproducibilidad antes de publicar un repositorio o artefacto.
- `docs/guides/pruebas-agentes.md`: matriz de pruebas para caminos de error, permisos, inyección,
  offline, canales y operación programada.

### Changed

- `docs/ROADMAP.md`: corregir “seis candidatos” por “ocho candidatos” e incorporar los patrones
  nuevos al alcance de la base.
- `docs/knowledge/offline-internacional.md`: documentar enlaces y tokens de propósito acotado como
  canal complementario, con revocación, expiración y límites de identidad.
- `README.md` y `CONTRIBUTING.md`: incorporar los patrones al resumen y enlazar la guía de
  publicación desde el flujo de pull requests.
- `docs/README.md`, `docs/knowledge/README.md` y `docs/guides/README.md`: incorporar los nuevos
  documentos a los índices y recorridos.
- `docs/knowledge/investigacion-chile.md` y `docs/guides/demo.md`: transcribir la rúbrica del track
  con sus preguntas orientadoras y enlazarla desde la guía de demo.

### Verificación

- Enlaces relativos: 35 documentos Markdown revisados, 0 destinos rotos.
- Documentos nuevos: 104–219 líneas, dentro del límite de 1000.
- Patrones de correo, teléfono y placeholders: sin hallazgos en los documentos nuevos.
- `git diff --check`: OK.
- Sin aplicación, dependencias ni build: el cambio es documental.

## Publicado — 2026-12-05 · base inicial

### Added

- Base pública de investigación y workflow para Yunta en <https://github.com/MatiAlevMe/yunta>.
- Contexto, roadmap, mapa documental, decisiones, backlog y política de seguridad.
- Investigación de Chile, comparación de ocho candidatos, competencia, requisitos offline e
  internacionalización y cross-check de FireGuard.
- Capa de ejecución rural, propuestas AgroReserve, HarvestGuard y AgroRecovery, y NFC como interfaz
  física con límites y fallback.
- Guiones de validación con usuarios y criterios de demo verificable.
- Workflow con plantillas, plan y handoff del slug de selección de proyecto.

### Verificación

- Sin aplicación, dependencias ni build: el cambio es documental.
- Enlaces relativos: 0 destinos rotos.
- Sin nombres del equipo, datos personales, rutas locales ni credenciales.
- `git diff --check` y `gitleaks` ejecutados antes de la publicación.
