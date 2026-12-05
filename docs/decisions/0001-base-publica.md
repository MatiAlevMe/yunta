# ADR 0001 — Base pública, alcance y licencia

- **Fecha:** 2026-12-05
- **Estado:** Aceptada
- **Decisores:** Equipo Track 4 y responsable del repositorio

## Contexto

El equipo necesita un lugar público para compartir investigación, evidencia, candidatos y workflow.
Todavía no hay una idea elegida ni una aplicación. Se dispone de experiencia previa en FireGuard, un
MVP con licencia AGPL-3.0, y de una plantilla documental MIT.

## Alternativas consideradas

1. Crear solo un repositorio privado hasta elegir el producto.
2. Crear una base pública documental y decidir el producto después de validar.
3. Crear una base pública con scaffold de aplicación antes de elegir el problema.

## Decisión

Se crea una base pública documental llamada **Yunta** en la organización `nightstar73`, con estas
condiciones:

- licencia MIT para el contenido original;
- documentación y workflow, sin aplicación ni stack elegido;
- atribución pública por roles, sin nombres hasta contar con consentimiento;
- comparación abierta de ocho direcciones, sin declarar ganador;
- núcleo internacional y requisitos offline definidos antes de implementar;
- ningún código de FireGuard incorporado.

## Consecuencias

- El equipo puede compartir y revisar investigación de inmediato.
- La selección del producto sigue siendo una decisión explícita y documentada.
- Un futuro scaffold requerirá un ADR de stack y arquitectura.
- Si se incorpora código AGPL de FireGuard, la licencia del derivado y las obligaciones de red deben
  revisarse antes del cambio.
- La marca “Yunta” queda pendiente de verificación ante INAPI u otra jurisdicción; este ADR no afirma
  disponibilidad comercial.
- Los nombres de integrantes no se publican hasta que cada persona lo autorice.

## Referencias

- `../../README.md`
- `../../NOTICE.md`
- `../knowledge/fireguard.md`
- `../../BACKLOG.md`
