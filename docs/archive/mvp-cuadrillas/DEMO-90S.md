# Demo de 90 segundos y pitch de 1:30 — borrador verificable

> **Estado:** guion preparado desde el recorrido E2E local verificado el 2026-12-06. Falta ensayarlo
> con la audiencia y el formato definitivos (T0) y grabar el respaldo. No atribuye impacto, piloto ni
> adopción. Si una acción no se ejecutó en el ensayo, no se presenta como producto actual.

## Antes de empezar

1. Reiniciar el escenario sintético (nunca sobre datos reales):
   `python -m yunta.demo --db data/demo.sqlite reset --yes`.
2. Cargar `DEMO_ACCESS_CODE` y los seis `DEMO_PASSWORD_*`; no mostrarlos en pantalla ni en Git.
3. Servir la build HTTP en un solo origen (`VITE_API_MODE=http`, `WEB_DIST`) o usar el deploy. El
   deploy público actual debe redesplegarse y reiniciarse antes de la demo.
4. Abrir perfiles separados (una cookie por origen): contratista en la ventana normal; W03, W01, W02 y
   W04 en ventanas incógnitas; revisor en otra. Tener la grabación de respaldo lista.
5. Confirmar que Faena A está seleccionada en el panel y que no hay asignaciones previas.

**Plan B:** si falla la red o el proyector, usar la grabación del recorrido verificado y declarar el
estado exacto en que quedó la base. No simular una aceptación en vivo.

## Guion de 90 segundos

| Tiempo | Qué se muestra | Acción concreta | Evidencia |
|---:|---|---|---|
| 0–15 s | Problema: personas viajan sin cupo mientras otra faena queda incompleta | Plano del panel con Faena A (3 cupos) y Faena B (2 cupos) | Datos sintéticos rotulados |
| 15–30 s | El contratista ve el estado operacional y convoca | «Convocar trabajador» → ofertas a W03, W01 y W02; la oferta no reserva cupo | Contadores de publicados/confirmados/disponibles |
| 30–50 s | Los trabajadores aceptan; el servidor confirma | W03, W01 y W02 pulsan «Aceptar cupo» y confirman; el panel refresca | Estado `CONFIRMADA` y comprobante operacional |
| 50–62 s | Cupo lleno y aviso inequívoco | W04 acepta con lista de espera; su vista muestra `NO VIAJES` | Estado `EN_ESPERA` en la vista del trabajador |
| 62–75 s | Cancelación y recuperación sin sobrecupo | Contratista cancela W02 con motivo; «Reintentar recuperación» ofrece la vacante a W04 | Vacante `OFFERED`, sin autoconfirmación |
| 75–85 s | W04 acepta la vacante | W04 inicia sesión, «Actualizar estado», acepta y confirma | `CONFIRMADA` con reemplazo y evento de recuperación |
| 85–90 s | Llegada sin señal y límites | Modo avión simulado, «Registrar llegada local», recarga y sincronización única | `SYNCED` y estado `ASISTIÓ`; límites explícitos |

**Cierre honesto (10 s fuera del cronómetro):** «Esto demuestra el flujo con datos sintéticos. No
demuestra adopción, ahorro ni reducción de inasistencia; eso requiere un piloto con medición.»

## Pitch de 1:30

| Tramo | Ideas | Límite |
|---:|---|---|
| 0:00–0:20 | El problema: coordinar cupos por llamadas y mensajes deja personas viajando sin cupo y faenas incompletas | Sin cifras de impacto propias |
| 0:20–0:45 | Yunta no es un portal de empleo: confirma cupos, evita doble compromiso y avisa «no viajes» | No prometer contratos, pagos ni verificación |
| 0:45–1:10 | El flujo mostrado: oferta ≠ reserva, aceptación explícita, cancelación con reemplazo y llegada offline | Solo funciones ejecutadas en la demo |
| 1:10–1:20 | La evidencia: pruebas de sobrecupo, doble compromiso, duplicados, recuperación y reinicio | Citar prueba, entorno y fecha |
| 1:20–1:30 | El siguiente paso: validar canal y comprensión con contratistas y trabajadores; piloto con medición | No afirmar tracción ni alianzas |

## Matriz breve de afirmación y evidencia

| Afirmación permitida | Evidencia de esta sesión | Límite |
|---|---|---|
| «La oferta no reserva cupo» | E2E: W04 queda `EN_ESPERA`; el panel no lo cuenta como confirmado | Canal simulado |
| «No hay sobrecupo» | Pruebas de concurrencia y cupos; E2E con 3 confirmados en Faena A | Datos sintéticos |
| «Una vacante se recupera» | E2E: cancelación de W02 → oferta a W04 → aceptación | Requiere lista de espera compatible |
| «La persona sabe si no tiene cupo» | Aviso `NO VIAJES` en la vista del trabajador | No sustituye un canal real |
| «La llegada se captura sin señal» | IndexedDB, recarga y sincronización única en el E2E local | No probado en móvil real |
| «El login limita la fuerza bruta» | `429` tras cinco fallos, con `Retry-After` | En memoria, por proceso |

## Frases que no se deben usar

- «En tiempo real» si la vista se actualiza al pulsar «Actualizar estado».
- «Integrado con WhatsApp/Meta» si el canal está en `simulated`.
- «Funciona offline» sin aclarar que la aceptación de cupos requiere servidor.
- «Ahorra X horas», «evita X viajes» o «reduce la inasistencia» sin piloto medido.
- «Verificado» para identidad, antecedentes o documentos: no existe esa función.

## Ensayo y evidencia

- [x] Ensayo mecánico: dos corridas E2E desde bases sucias distintas, reinicio al mismo hash
  `104b22b4…` y resultado OK (16 s y 14 s de automatización).
- [ ] Ensayo narrado y cronometrado de 90 s con la audiencia objetivo.
- [ ] Grabación de respaldo.
- [ ] Confirmar que cada frase del pitch apunta a una fila de la matriz.
- [ ] Registrar el estado final de la base y no reutilizarlo como demo limpia.
