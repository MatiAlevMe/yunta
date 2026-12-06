# Validación de contratos y documentación de API

**Consultado:** 2026-12-06 · **Naturaleza:** investigación durable · **No es un ADR ni autoriza dependencias.**
**Alcance:** cómo ver, probar y validar el contrato HTTP del Core sin pagar y sin duplicar la lista de rutas.

## 1. Problema

El Core expone `/openapi.json` y `/docs`, pero el equipo necesita una forma gratuita de:

- ver todas las rutas y DTO sin mantener una copia manual;
- comprobar que la implementación cumple el contrato declarado;
- probar flujos con datos sintéticos antes de la demo;
- compartir una vista legible con personas que no van a leer el código.

“Ver el contrato” y “validar el comportamiento” son cosas distintas. Importar un OpenAPI en una
herramienta no demuestra que la API funcione.

## 2. Lo que ya existe en el repositorio (verificado)

| Elemento | Evidencia |
|---|---|
| Contrato OpenAPI generado por FastAPI | `/openapi.json`; Swagger en `/docs` |
| Pruebas del contrato | `app/backend/tests/test_openapi.py` |
| Qué cubren esas pruebas | OpenAPI 3.x válido, `operation_id` únicos, esquemas `CookieSession` y `DemoAccess`, rutas futuras separadas en `x-future-routes` |
| Autenticación demo | Login usuario/contraseña con cookie `HttpOnly` (ADR 0006); `X-Demo-Access` queda como fallback oculto (D16) |
| Datos | Solo sintéticos en `demo.sqlite` |

Conclusión: no hace falta comprar una herramienta para ver el contrato. Hace falta una capa de
validación de comportamiento y, opcionalmente, una vista más cómoda.

## 3. Opciones evaluadas

| Herramienta | Licencia / costo | Qué aporta | Límite o riesgo |
|---|---|---|---|
| **Apidog** | Gratis hasta 4 usuarios; planes pagados desde ~US$9/usuario/mes | Importa OpenAPI 3.0/3.1 y Swagger 2.0; permite probar requests, mockear, documentar y compartir una vista | SaaS: el contrato y las pruebas viven en su nube; requiere cuenta; no ejecuta la app por sí solo |
| **Schemathesis** | MIT, gratis, sin cuenta | Lee `/openapi.json` y genera pruebas: valida respuestas, errores 500, códigos, esquema y flujos encadenados; reporte HTML | Envía requests reales que crean y modifican datos; solo demo/staging |
| **Scalar** | MIT, gratis; autohospedado | Referencia y cliente de API desde OpenAPI; integración con FastAPI | No valida comportamiento; si se usa como servicio administrado, es otra cuenta externa |
| **Redocly CLI** | MIT, gratis | Lint y bundle de OpenAPI; detecta errores y estilo | No prueba la implementación |
| **Swagger UI de FastAPI** | Gratis, ya instalado | Explorar y probar requests manualmente desde `/docs` | No genera pruebas automáticas ni detecta *drift* por sí solo |

### 3.1 Detalle de Apidog

Según su documentación comercial consultada el 2026-12-06:

- plan gratuito para equipos de hasta **4 usuarios**;
- incluye diseño, pruebas, mocks, documentación y colaboración en tiempo real;
- importa OpenAPI 3.0, OpenAPI 3.1 y Swagger 2.0;
- los lectores de documentación compartida no cuentan como miembros;
- al superar el plan gratuito, el equipo pasa a solo lectura hasta pagar.

Es una buena opción si el equipo quiere una GUI compartida. No es necesaria para validar el Core y no
debe convertirse en la fuente de verdad del contrato.

### 3.2 Detalle de Schemathesis

- Licencia MIT; se ejecuta con `uvx schemathesis run` sin instalación permanente.
- Genera casos desde OpenAPI, GraphQL o gRPC; incluye pruebas con estado y reporte HTML offline.
- Para FastAPI puede probar la app en proceso con `--app modulo:app`, sin levantar un servidor.
- Sus propios documentos advierten que envía requests que crean, cambian y borran datos: apuntarlo a
  desarrollo o staging, nunca a producción.
- No reemplaza las pruebas de negocio T-01 a T-11; las complementa con casos de borde.

### 3.3 Detalle de Scalar y Redocly

- **Scalar** es MIT y se puede autohospedar; su valor es la presentación y el cliente, no la validación.
- **Redocly CLI** es MIT y sirve para lint/bundle; su valor es detectar un OpenAPI incompleto o
  inconsistente antes de publicarlo.

## 4. Comparación para Yunta

| Necesidad | Opción recomendada | Motivo |
|---|---|---|
| Ver todas las rutas y probar a mano | `/docs` actual; **Scalar** si se quiere una vista mejor | Sin cuenta y sin costo |
| Compartir una vista con el equipo | **Apidog gratis** (hasta 4) o Scalar autohospedado | Apidog es más colaborativo; Scalar no saca el contrato del repo |
| Validar que la API cumple el contrato | **Schemathesis** | Es la única de la lista que genera y ejecuta pruebas contra la app |
| Revisar calidad del OpenAPI | **Redocly CLI** | Lint rápido y gratuito |
| Pruebas de negocio y demo | Suite T-01 a T-11 del MVP | Ninguna herramienta externa conoce las reglas de cupos |

## 5. Recomendación (no vinculante)

Para el P0, sin agregar dependencias al runtime:

1. Mantener `/openapi.json` como contrato único y no duplicar rutas en Markdown.
2. Cuando se autorice, ejecutar **Schemathesis** contra una copia desechable de `demo.sqlite`, con
   `X-Demo-Access` inyectado por entorno y reporte HTML fuera de Git.
3. Ejecutar **Redocly CLI** sobre el OpenAPI exportado para detectar inconsistencias.
4. Usar **Apidog gratis** solo como vista colaborativa opcional para el equipo; importar el OpenAPI,
   nunca secretos ni datos reales.
5. Si se adopta cualquiera de estas herramientas como dependencia, CI o servicio externo, redactar un
   ADR y pedir autorización explícita (AGENTS §7).

## 6. Límites y riesgos

- **Datos:** Schemathesis modifica la base. Usar una copia desechable; nunca Railway productivo ni
  datos reales.
- **Secretos:** `DEMO_ACCESS_CODE` y los códigos derivados van por variable de entorno; no se commitean
  ni se pegan en reportes.
- **Servicios externos:** Apidog recibe el OpenAPI (sin PII), pero es un tercero; revisar términos,
  retención y quién tiene acceso.
- **Falsa validación:** un lint o una importación exitosa no demuestran que los flujos funcionen.
- **Cambios de plan:** los límites gratuitos pueden cambiar; reverificar antes de adoptar.
- **Autorización:** agregar dependencias, CI o cuentas requiere aprobación en el momento; esta nota no
  la concede.

## 7. Preguntas abiertas

- ¿Quién es el responsable de ejecutar y registrar la validación?
- ¿Se excluyen webhooks y rutas destructivas en la primera pasada?
- ¿El equipo acepta que el OpenAPI se importe en un SaaS como Apidog?
- ¿La validación se queda como procedimiento manual o se integra a CI? Lo segundo requiere ADR.

## 8. Fuentes

Consultadas el 2026-12-06:

- Apidog, planes y facturación: <https://apidog.com/help/plans-and-pricing/plans-introduction>
- Apidog, precios: <https://apidog.com/pricing>
- Apidog, importar OpenAPI: <https://docs.apidog.com/import-openapi-spec-635046m0>
- Schemathesis, pruebas de apps Python/FastAPI: <https://schemathesis.readthedocs.io/en/stable/guides/python-apps/>
- Schemathesis, referencia CLI: <https://schemathesis.readthedocs.io/en/stable/reference/cli/>
- Schemathesis, autenticación: <https://schemathesis.readthedocs.io/en/stable/guides/auth/>
- Schemathesis, repositorio y licencia MIT: <https://github.com/schemathesis/schemathesis>
- Scalar, repositorio y licencia MIT: <https://github.com/scalar/scalar>
- Redocly CLI, repositorio: <https://github.com/Redocly/redocly-cli>
