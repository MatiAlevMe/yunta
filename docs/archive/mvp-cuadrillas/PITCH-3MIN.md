# Pitch de 3 minutos (ronda de mesas) y versión de escenario de 4 minutos

> **Estado:** guion para ensayar. Se apoya en el recorrido de [`DEMO-90S.md`](DEMO-90S.md) y respeta su
> matriz de afirmación y evidencia. Rosa y don Segundo son personajes ilustrativos, no usuarios
> entrevistados; el guion lo dice en voz alta. No atribuye impacto, piloto ni adopción.

## Idea central

Un solo hilo: **Rosa**. La demo es su historia, no un recorrido de pantallas.

- Primero ve «NO VIAJES» en su teléfono y se ahorra el viaje.
- Después una compañera cancela y la vacante vuelve a ofrecerse a Rosa.

La frase que debe quedar en el jurado: **«una oferta no es una reserva»**.

## Guion hablado (≈ 3:00)

Una sola persona habla. No hay saludo ni presentación del equipo: se parte directo por el problema.

### 0:00–0:25 · Problema (sin pantalla; mirar al juez)

> Son las cinco de la mañana. Imaginen a Rosa, temporera de poda. Toma dos buses para llegar a una
> faena… y cuando llega, el cupo ya se llenó. Perdió el día, el pasaje y el trabajo.
>
> Y a dos predios de ahí, una cuadrilla quedó incompleta porque alguien canceló anoche y nadie se enteró.
>
> Hoy eso se coordina con llamadas, mensajes y un «me dijeron que sí». Nadie tiene un solo estado de
> verdad: ni Rosa, ni el contratista.

### 0:25–2:05 · Demo (mostrar, no explicar la interfaz)

Contratista en la ventana normal; las trabajadoras, en ventanas incógnitas ya con sesión iniciada.

| Tiempo | Decir | Hacer en pantalla |
|---:|---|---|
| 0:25 | «Esto es Yunta, con datos sintéticos. Don Segundo, contratista, tiene una faena de poda con tres cupos.» | Panel de contratista, Faena A |
| 0:35 | «Convoca. Salen ofertas. **Ojo: una oferta no reserva nada.**» | «Convocar trabajador» |
| 0:45 | «Tres aceptan y el servidor confirma. Cupo lleno.» | Aceptar en W03, W01 y W02; el panel muestra `CONFIRMADA` |
| 1:00 | «Rosa también acepta… y miren qué le dice su pantalla: **no viajes**. Se enteró en su casa, no en el paradero.» | W04 acepta y queda `EN_ESPERA`; mostrar `NO VIAJES` |
| 1:15 | «Ahora a una de las tres le sale algo y cancela.» | Cancelar a W02 con motivo |
| 1:25 | «Don Segundo pide recuperar: la vacante se le ofrece a Rosa. Ella decide.» | «Reintentar recuperación»; W04 pulsa «Actualizar estado» y acepta |
| 1:40 | «Cupo cubierto, sin sobrecupo, sin una sola llamada.» | Panel: `CONFIRMADA` con reemplazo |
| 1:50 | «Y cuando llega a la faena sin señal, registra su llegada en modo avión; al volver la señal se sincroniza una sola vez.» | Registrar llegada local, recargar, `SYNCED` y `ASISTIÓ` |

### 2:05–2:35 · Innovación (decirlo antes de que lo pregunten)

> Ya existen bolsas de empleo y aplicaciones de *match*. Nosotros no competimos en encontrar trabajo.
> Resolvemos lo que pasa **después**: que nadie quede con dos faenas a la misma hora, que nadie viaje sin
> confirmación y que una cancelación sea un reemplazo y no un hueco.
>
> La diferencia no es el chat ni la IA: es que el sistema, no la conversación, decide quién tiene cupo. La
> oferta no reserva, la aceptación sí, y nunca confirmamos a nadie por inferencia.

### 2:35–2:50 · Qué sigue

> Esto es una demo con datos sintéticos: todavía no medimos impacto. Lo que sigue es probar el canal con
> teléfonos reales y un piloto con un contratista y su cuadrilla, midiendo viajes sin cupo y vacantes
> recuperadas. Después, más faenas y más contratistas.

### 2:50–3:00 · Cierre en dos frases

> **Hicimos Yunta para que un contratista agrícola confirme quién tiene cupo antes de que salga el bus,
> resolviendo que gente como Rosa viaje horas hacia una faena que ya está llena.**
> **Y si alguien cancela, la vacante vuelve a ofrecerse, sin pasar por encima de nadie.**

## Versión de escenario (4:00, micrófono y láminas)

Se agregan 60 s sin cambiar el hilo. Las láminas acompañan, no se leen.

| Lámina | Contenido | Para qué |
|---|---|---|
| 1 | Una sola imagen con el texto «NO VIAJES» | Fija la idea mientras se cuenta el problema |
| 2 | Tres palabras: «Oferta ≠ reserva» | Acompaña la innovación |
| 3 | La frase de cierre | Queda en pantalla durante las preguntas |

Añadidos posibles (elegir uno por tiempo, no todos):

- **+30 s al problema:** una frase más sobre quién sufre el costo del viaje inútil y del cupo vacío.
- **+30 s a la demo:** mostrar al revisor (solo lectura) para decir que cada cambio deja un evento.
- **+20 s al cierre:** el Pasaporte Laboral como siguiente capa, dicho como «lo estamos construyendo», no
  como función probada con un proveedor real.

## Matriz de afirmación y evidencia

Cada frase fuerte del guion apunta a algo ejecutado. Detalle y límites en la matriz de
[`DEMO-90S.md`](DEMO-90S.md#matriz-breve-de-afirmación-y-evidencia).

| Frase del pitch | Evidencia | Límite que hay que saber |
|---|---|---|
| «Una oferta no reserva nada» | E2E: W04 queda `EN_ESPERA` y no cuenta como confirmada | Canal simulado |
| «Sin sobrecupo» | Pruebas de concurrencia y E2E con 3 confirmados | Datos sintéticos |
| «No viajes» | Aviso en la vista del trabajador | No sustituye un canal real |
| «La vacante vuelve a ofrecerse» | E2E: cancelación de W02 → oferta a W04 → aceptación | Requiere lista de espera compatible; la oferta no se autoconfirma |
| «Registra la llegada sin señal» | IndexedDB, recarga y sincronización única | Solo el registro de llegada; aceptar cupos requiere servidor; no probado en móvil real |
| «Nunca confirmamos por inferencia» | Regla de dominio: no hay confirmación sin aceptación explícita | — |

## Qué no decir (y por qué)

- No presentar al equipo ni leer láminas: se pierde el minuto más valioso.
- No nombrar frameworks, bases de datos ni proveedores: los jueces no son técnicos.
- No decir «en tiempo real» (la vista se actualiza con «Actualizar estado»), «integrado con WhatsApp»
  (el canal está en sandbox sin prueba live), «ahorra X» ni «reduce la inasistencia» (no hay piloto).
- No decir «verificado» para identidad, antecedentes o documentos: esa función no existe.
- No presentar a Rosa como una persona real ni una cifra de viajes perdidos como dato propio.

## Si algo falla

- **Demo caída o lenta:** no disculparse. Decir «sigamos con el registro del recorrido» y pasar a la
  grabación de respaldo, declarando que es una grabación.
- **Una ventana sin sesión:** seguir con las otras y volver al hilo de Rosa; la idea cabe en tres pasos
  (convocar, «no viajes», recuperar).
- **Tiempo:** si a 2:05 va atrasado, cortar la parte offline; es lo primero que se sacrifica.

## Preguntas probables y respuestas honestas

| Pregunta | Respuesta |
|---|---|
| ¿En qué se diferencia de AgroJob o MiEst? | Esas declaran perfil, *match* y portal de empleo. Nosotros empezamos donde ellos terminan: cupos consistentes entre varias faenas, aviso de no viaje y recuperación. |
| ¿Dónde está la IA? | El motor de cupos es determinista a propósito: no queremos que un modelo decida quién viaja. La IA está en el Pasaporte Laboral, siempre con confirmación humana, y su prueba con el proveedor real sigue pendiente. |
| ¿Hablaron con usuarios? | Todavía no está validado con contratistas ni trabajadores; es lo primero del piloto. Hoy mostramos que el flujo funciona, no que el mercado lo pide. |
| ¿Funciona por WhatsApp? | Está integrado el sandbox de Twilio, pero la prueba entre dos teléfonos reales sigue pendiente; la demo usa un canal simulado. |
| ¿Cuánto ahorra? | No lo sabemos y no vamos a inventarlo. Por eso el piloto mide viajes sin cupo y vacantes recuperadas. |
| ¿Quién paga? | La hipótesis es el contratista que ya tiene su base de trabajadores; no está validada. |
| ¿Y si no hay señal? | Se captura localmente la llegada y se sincroniza después. Confirmar cupos sí necesita servidor; por eso la alternativa por SMS o llamada es trabajo futuro. |
| ¿Datos reales? | No. Todo es sintético; no usamos RUT, nombres ni contactos reales. |

## Ensayo

- [ ] Cronometrar tres corridas completas; objetivo: 2:50 a 3:00, sin pasarse.
- [ ] Ensayar una vez con la demo caída y pasar a la grabación sin disculpas.
- [ ] Una sola voz; si hablan dos, ensayar el relevo (en la demo, no en el problema).
- [ ] Probar de pie y proyectando la voz, con la pantalla orientada al jurado.
- [ ] Reiniciar la base de demo antes de cada mesa (`DEMO-90S.md`, «Antes de empezar»).
- [ ] Revisar cada frase de la matriz contra el estado real de la base y del despliegue ese día.
