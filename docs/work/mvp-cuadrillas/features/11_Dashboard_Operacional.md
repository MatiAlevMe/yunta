# F11 — Dashboard operacional y territorial, interfaz del trabajador

**Prioridad A · funcionalidad e impacto.** Depende 01, 04, 06–08; consume extensiones 09, 10, 12–16 mediante flags/capacidades. Dueño frontend; no calcular estado de cupos ni ranking en JS. No hay frontend en el árbol inspeccionado; stack UI por ADR, reutilizar el scaffold del equipo si aparece. No crear interfaces independientes para cada feature.

## Arquitectura UX

Dos experiencias: contratista en pantalla web (desktop/tablet responsive) y trabajador en WhatsApp/texto con vista móvil opcional de sus ofertas. Accesibilidad: acciones primarias claras, tipografía legible, contraste, foco visible, teclado, labels para inputs, números/estados con texto e icono, no solo color; lenguaje de terreno, no mostrar notación matemática salvo detalle técnico. Una acción por paso, evitar formularios largos, mantener condiciones críticas a la vista al aceptar. Sin modal para cada lectura, confirmación para mutaciones sensibles. Estado de carga, vacío, error, datos desactualizados, sin conexión y permiso denegado explícitos. Demo synthetic banner permanente.

## Pantallas y componentes

1. **Resumen contratista:** encabezado fecha/zona, última actualización y conectividad; 3 indicadores principales `jornadas completadas bilateralmente` (si F13), `cobertura confirmada / requeridas`, `vacantes recuperadas`. Avisos no-viaje y tiempo de reemplazo secundarios; no etiquetar avisos como viajes evitados. Si solo llegadas registradas, no mostrar «jornadas completadas». Impacto simulado en sección separada.
2. **Faenas A/B:** tarjetas con título, fecha/horario, capacidad, confirmados, reservas activas, disponibles, espera, déficit potencial, estado de transporte. Barra segmentada que suma ocupados+disponibles=capacidad, espera fuera de barra. Link a detalle; botón crear faena. No mostrar 100% cobertura potencial como 100% asistencia.
3. **Detalle faena:** oferta canónica, cupos/estado por assignment (aliases), timeline de aceptación/cancelación/reemplazo, lista de espera autorizada, acción de convocatoria/revisión; recibo operacional y Proof al cierre. `expected_version` en mutaciones, si 409 recargar y no repetir automáticamente acción material.
4. **What-If:** tarjeta de diagnóstico de brecha y alternativas (08); comparación global y por faena, supuestos, estado solver y botón aprobar. Extensión económica (14) muestra costo, contribución esperada, beneficio neto y punto de equilibrio, inputs editables; mostrar escenarios sin mejora. Aplicación separada de simulación.
5. **Confianza:** estados/citas (09), evaluación agregada con denominador (10), alertas documentales si autorizadas. No crear sellos falsos. Mostrar futuras capacidades separadas con `no implementado / sin validez` si el equipo necesita maqueta; nunca botones falsos activos.
6. **Asistencia/Proof:** lista de llegadas pendientes, confirmación de salida, estado bilateral, conflictos a resolver, offline pending (13/16). No exponer códigos de otros trabajadores al público.
7. **Resultados simulados:** B0/B1/B2 con config, seeds, cantidad de réplicas, intervalo e indicador de fuente sintética. Exportar artefacto validado, no editar resultados en UI. Estado «sin corrida» si falta JSON válido.
8. **Trabajador:** oferta con pago/unidad, lugar, horario, transporte, plazo, botón aceptar/rechazar, espera/no viaje inequívoco; después confirmación y código F13; cancelar explícitamente, estado de respuesta y alternativa compatible; perfil (03), evaluación (10) y revisión de prueba. No requiere nueva app para flujo WhatsApp.

## Contrato UI/API

`GET /api/dashboard?date=YYYY-MM-DD` retorna `as_of`, `snapshot_version`, `provenance`, `demo_run_id`, `capabilities` (bool/estado por feature), `summary` con counts/denominadores, `faenas[]` (versiones, ocupación, estados y razones), `recovery`, `alerts[]`, `recent_events[]` saneados y paginados, `proof_counts?`, `simulation_artifact_ref?`. Backend calcula proyecciones usando una lectura consistente; UI formatea. `GET /api/faenas/{id}` y `/workers/me/assignments` por rol. Polling 2–5 s configurable para demo, backoff al perder red, refetch tras mutación, abortar respuestas viejas si snapshot_version inferior o `demo_run_id` cambia. SSE/WebSocket solo si stack aprobado y tiempo permite; no agregar por espectáculo. Mostrar última actualización y stale tras umbral configurable. No mostrar capacidad no disponible como cero si API falló.

## Tareas y pruebas

- Construir design tokens y componentes reutilizables: StatusChip con texto, MetricCard con denominador, CapacityBar, Timeline, OfferCard, ErrorState, ConfirmDialog, ScenarioComparison, ProvenanceLabel. No saturar dashboard con todas las funciones en primera vista.
- Integrar API cliente tipado y manejo de auth, reintentos GET, idempotency key única por acción (reutilizar al retry). No actualizar confirmación optimista: mostrar «procesando» hasta respuesta backend. Aplicar filtros de rol y permisos también en API.
- UI01 screenshot responsive 360px/desktop y teclado; UI02 capacidad/barra consistente; UI03 aceptar/cancelar actualiza tras respuesta real; UI04 409 stale recuperable; UI05 modo avión conserva captura F16, no promete confirmación; UI06 provider failure y loading; UI07 flags ocultos/no acción fake; UI08 denominadores/etiquetas simuladas; UI09 acceso de trabajador a faena ajena denegado; UI10 prueba flujo 90s con datos reales de API; UI11 reset invalida caché; UI12 proof disputado no suma jornada.

**DoD:** flujo de dos roles con API real, sin datos hardcodeados en métricas, acciones y cambios visibles, pruebas manuales y capturas sintéticas. Aportar a jurado con evidencia y una vista clara, no cantidad de pantallas.
