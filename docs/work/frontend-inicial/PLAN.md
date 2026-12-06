# PLAN — frontend-inicial

**Slug:** `frontend-inicial` · **Rama:** `feat/frontend-inicial` (local, desde `develop`) · **Responsable de rol:**
carril Frontend/UX; nominal en vacío explícito.

## Problema

La web de `develop` (`app/web`) funciona contra el backend, pero su identidad visual y su arquitectura
de navegación no corresponden al diseño de producto V4 (*Yunta, simple por diseño*): colores Tailwind
genéricos, pestañas técnicas y pantallas que mezclan tareas. El PDF V4 (externo al repositorio) es la
fuente visual; `develop` es la fuente funcional.

## Alcance

1. Design system reutilizable: paleta (Bosque, Verde acción, Marfil, Tinta, Ámbar, Rojo suave),
   tipografía Lato con respaldo de sistema, escala 4/8/16/24/32, objetivos táctiles ≥44 px, foco visible,
   estados reutilizables (cargando, vacío, permiso, IA no disponible, datos cambiaron, sin conexión).
2. Navegación por rol: contratista con menú lateral (Inicio, Faenas, Personas, Planificación,
   Mensajes, Confianza, Terreno, Resultados); trabajador con tres destinos (Inicio, Chat, Pasaporte);
   revisor con vistas de lectura; pasaporte público sin navegación privada.
3. Pantallas A01, C01–C15, I01–I07, H01, T01–T08, S01–S02, F01–F04, W01–W21, H03–H05, P01–P02,
   R01–R02 y X01 conectadas a endpoints reales del backend existente.
4. Cliente HTTP completado para las brechas marcadas “UI por completar” en el PDF.
5. Validación con Playwright: recorrido funcional, capturas, responsive y accesibilidad básica.

## Fuera de alcance

- Q01–Q03 (WhatsApp): son el canal externo, no pantallas web.
- Cambios de backend salvo bloqueo de integración justificado y documentado.
- Boletas, liquidaciones, firma y pagos.
- Merge a `develop` o push (requiere autorización explícita).

## Decisiones

- Se reutiliza `HttpYuntaApiClient` y los contratos de `src/contracts`; las vistas antiguas se
  reemplazan por pantallas por tarea.
- Router propio mínimo (History API) para no agregar dependencias sin ADR.
- El modo mock queda solo para desarrollo sin backend; las capacidades nuevas responden “no disponible
  en modo mock” en vez de simular éxito.

## Tareas verificables

| # | Tarea | Verificación |
|---|---|---|
| 1 | Tokens y componentes del DS | `npm run typecheck` y captura de componentes |
| 2 | Shells y router por rol | navegación por teclado y por rol en Playwright |
| 3 | Pantallas contratista | recorrido contra backend local HTTP |
| 4 | Pantallas trabajador y pasaporte | recorrido contra backend local HTTP |
| 5 | Público, revisor y soporte | lectura sin sesión y con rol revisor |
| 6 | QA visual, responsive y a11y | capturas 1280/768/375 y revisión de foco/etiquetas |

## Riesgos

- Funciones condicionadas por banderas (LLM, Croma, What-if apply, voz) responden 503/409 en local:
  la UI debe mostrar el estado real, no simular éxito.
- Datos demo sintéticos (montos, nombres) no coinciden con los ejemplos del PDF; se muestran tal como
  los entrega el backend.
