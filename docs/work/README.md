# work/ — trabajos activos

Pueden coexistir varios slugs. Cada uno representa una unidad de trabajo con alcance, responsable y
rama propios; `docs/README.md` mantiene el índice completo.

- `PLAN.md`: objetivo, alcance, tareas y riesgos (≤300 líneas).
- `HANDOFF.md`: estado, verificación y siguiente acción (≤175 líneas).
- Cada slug se trabaja en una rama corta creada desde `develop`; la rama concreta se declara en su
  `PLAN.md` o `HANDOFF.md`.
- El handoff de cada slug es la fuente de verdad de ese slug, no de todo el repositorio.
- Si dos personas necesitan el mismo slug, lo dividen o coordinan antes de editar.
- La investigación reusable se extrae a `../knowledge/`.
- Al cerrar, el slug se mueve a `../archive/` y se registra en `CHANGELOG.md`.
- Los blueprints y planes tácticos sueltos en este nivel son propuestas de trabajo no vigentes. No
  reemplazan el ADR, la especificación ni el `HANDOFF.md` del slug activo; se leen solo como antecedente.
