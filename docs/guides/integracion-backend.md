# Integración con el backend del MVP

> Procedimiento para conectar funciones, agentes y frontend al Core sin duplicar escritura de estado.
> Especificación de arquitectura: `docs/work/mvp-cuadrillas/backend/INTEGRACION_BACKEND.md`. Ante
> contradicción, mandan los ADR 0002, 0003 y 0004.

## 1. Qué existe hoy

| Capacidad | Estado | Dónde |
|---|---|---|
| Contratos, DTO y errores | Implementado | `app/backend/yunta/contracts/` |
| Migraciones con checksum e invariantes I1–I8 + tablas de extensión | Implementado (`001`–`005`) | `app/backend/yunta/persistence/` |
| Cupos, FIFO, recuperación, llegadas, panel y export CSV (F12/F16) | Implementado | `app/backend/yunta/services/`, `api/routes.py` |
| API demo con roles, tenant, `/ready`, `/session`, `/workers`, `/demo/*`, `/arrivals/sync` | Implementado | `app/backend/yunta/api/` |
| Idempotencia, outbox, callbacks y jobs | Implementado | `yunta/services/idempotency.py`, `yunta/jobs/` |
| Fixtures, reset, smoke y CLI | Implementado | `yunta/demo/` |
| OpenAPI y contrato de extensiones | Implementado | `/openapi.json`, `yunta/contracts/extensions.py` |
| Canal WhatsApp y Voz D23 (`es` ↔ `ht`) | Implementado (pruebas live Meta/ElevenLabs pendientes) | `yunta/integrations/` (`whatsapp.py`, `voice.py`, `core_bridge.py`, `webhook_router.py`) |
| Motores integrados: YOE (F05), Smart Recovery (F07), What-If (F08/F14), Confianza (F09/F13/F10/F03) | Implementado (read-only sobre cupos; Croma fail-closed) | `app/backend/yunta/engines/`, `yunta/api/engines_routes.py` |

## 2. Conectar el frontend

1. Levantar el backend: `cd app/backend && python -m uvicorn yunta.main:app --port 8000`.
2. Definir `DEMO_ACCESS_CODE` en el entorno (secreto propio de 16 o más caracteres, nunca en Git) y crear
   la base demo: `python -m yunta.demo --db data/demo.sqlite reset --yes`. Sin secreto no se crean sesiones.
3. Usar los códigos derivados del secreto: `<secreto>-C` (contratista) y `<secreto>-W01`…`<secreto>-W09`
   (trabajadores). En Railway, `DEMO_SEED_IF_EMPTY=true` siembra la base vacía al arrancar.
4. Enviar el encabezado `X-Demo-Access` en cada llamada.
5. Consumir `/openapi.json` como contrato; no calcular la verdad operacional en el cliente.

El actor siempre viene de la sesión. Un `worker_id`, `tenant_id` o `actor_type` en el payload se rechaza
con 422.

## 3. Reglas que un integrador no puede saltarse

- La oferta **no** reserva cupo; confirma el primer SÍ válido (ADR 0003 D1).
- Ningún callback de entrega, evaluación, QR o resultado de optimización confirma una asignación.
- Toda mutación que llega por HTTP usa `idempotency_key` cuando el cliente puede reintentar.
- El envío externo ocurre fuera de la transacción; un fallo deja `outbox` pendiente.
- Las funciones F02–F16 solo se exponen con su propio ADR y estado `autorizada` (ADR 0004 D5).
- `/api/voice/*` y `/static/audio` no se montan (D23).

## 4. Agregar una extensión

1. Implementar el puerto correspondiente en `yunta/contracts/ports.py`: `available()` y el método de
   su capacidad (`propose`, `propose_patch`, `send`, `fetch` o `transcribe`).
2. Declarar un `ExtensionManifest` con `contract_version` igual a `CONTRACT_VERSION`.
3. Registrarla con `register_extension(registry, manifest, port)`.
4. Si la capacidad está deshabilitada, devolver error tipado; no simular éxito.

Ejemplo ejecutable: `app/backend/examples/example_extension.py`. No escribe tablas centrales ni reserva
cupos. La prueba C24 verifica el registro y rechaza manifiestos o adaptadores incompatibles.

## 5. Verificación antes de declarar integrado

```bash
cd app/backend
python -m pytest -q tests
python -m yunta.demo --db data/demo.sqlite smoke
```

`smoke` sale con código 0 solo si no hay sobrecupo, doble compromiso, confirmación sin recibo,
transporte excedido ni llegada duplicada. Un resultado verde local no habilita afirmar canal real,
impacto ni piloto.

## 6. Rutas y funciones futuras

`/api/capabilities` informa qué puertos y motores están disponibles en esta instancia (`capabilities`, `engines`, `integrations`) y lista las funciones pendientes separadas en `future_functions`. Una capacidad `false` o `disabled` significa deshabilitada o no verificada, nunca “fallback silencioso”.
