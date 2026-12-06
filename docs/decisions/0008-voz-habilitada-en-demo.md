# ADR 0008 — Voz habilitada en el entorno de demo

- **Estado:** Aceptada el 2026-12-06 por decisión del responsable de coordinación; ratificación del
  equipo en T0 pendiente.
- **Relación con ADRs previos:** precisa el alcance de [`ADR 0003`](0003-arquitectura-mvp-cuadrillas.md)
  D23. No reabre el P0 del ADR 0002 ni cambia la regla de consentimiento explícito.

## Contexto

El ADR 0003 D23 dejó `VOICE_ENABLED` apagado por defecto y condicionó su activación a que pasaran T-01 a
T-06 y la prueba real del canal de texto (B-010). Esa condición no se cumplió.

Durante la auditoría del 2026-12-06 se observó que el despliegue público responde
`voz: configured_not_probed`, motivo que solo emite el adaptador de ElevenLabs cuando la bandera está
activa y hay clave configurada. Es decir: el servicio ya opera con `VOICE_ENABLED=true`, en desacuerdo
con el texto de D23.

Apagar la voz habría dejado sin efecto el trabajo de integración ya desplegado y sin forma de verificar
la credencial. El equipo decidió mantenerla activa y registrar la excepción en lugar de dejar una
contradicción entre el documento y el servicio.

## Decisión

1. El entorno de demo puede operar con `VOICE_ENABLED=true` y `ELEVENLABS_API_KEY` cargada.
2. Se mantienen todas las condiciones de D23 que protegen el flujo:
   - una nota de voz nunca confirma ni cancela por sí sola; exige eco escrito y respuesta `1`;
   - el backend no monta `/api/voice/*` ni `static/audio`;
   - el audio se procesa en memoria y no se guarda en disco ni en la base;
   - las voces de integrantes no se graban ni publican sin autorización.
3. La voz sigue fuera del guion de 90 segundos hasta que B-124 registre una prueba en vivo con audio
   real en `es` y, si hay hablante, `ht`.
4. La verificación de credencial se hace con `VERIFY_VOICE_PROVIDER=true`, que sondea `/v1/voices` y
   deja el estado en `LIVE_TESTED` o `DEGRADED`. El valor de la variable no se commitea.

## Alternativas consideradas

- **Apagar la voz hasta cumplir D23.** Es la lectura estricta del ADR, pero deja sin verificar una
  integración ya desplegada y sin evidencia para decidir si sirve.
- **Diferir la decisión a T0.** Mantiene la contradicción mientras tanto y bloquea B-124.
- **Retirar la voz del código.** Descarta trabajo útil y no resuelve el estado del despliegue.

## Consecuencias

- El P0 **no** puede afirmar que cumple D23; el handoff de `verificacion-core` y `BACKLOG.md` B-129 lo
  registran como excepción aceptada.
- La demo no presenta la voz como función operativa mientras B-124 siga abierto.
- El costo y la latencia de ElevenLabs siguen sin medir; se documentan cuando exista una prueba real.
- Si el equipo decide volver al texto puro, basta `VOICE_ENABLED=false`: no hay migración ni dato que
  revertir.
- Cualquier uso con audio de personas reales exige además cerrar B-006 (retención y consentimiento).
