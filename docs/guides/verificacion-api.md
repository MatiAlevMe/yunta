# Verificación del contrato de API

> Procedimiento **propuesto y no ejecutado** al escribirlo. No autoriza instalar dependencias ni agregar
> CI: eso requiere autorización explícita (AGENTS §7). Los resultados reales se registran en el
> `HANDOFF.md` del slug, no aquí.
>
> Investigación y comparación de herramientas: `docs/knowledge/validacion-contratos-api.md`.

## 1. Cuándo usarla

- Antes de declarar una ruta, DTO o capacidad como “lista”.
- Antes de la demo, para detectar errores 500, respuestas fuera de esquema o autenticación mal aplicada.
- Después de cambiar contratos, migraciones o reglas de cupos.

No reemplaza las pruebas de negocio T-01 a T-11 ni la matriz de afirmación–evidencia del `PLAN.md`.

## 2. Precauciones

- Usar una **base demo desechable**. Schemathesis crea, modifica y borra datos.
- **Nunca** apuntar a Railway productivo, a una base con datos reales ni a un entorno compartido.
- No commitear `DEMO_ACCESS_CODE`, `DEMO_PASSWORD_*`, códigos derivados, cookies, reportes con datos ni
  capturas con secretos.
- El login demo usa usuario/contraseña y cookie `HttpOnly` (ADR 0006). `X-Demo-Access` sigue disponible
  como fallback oculto para pruebas, pero no es el flujo principal.
- No usar la sesión del contratista para rutas de trabajador ni al revés; un 403 esperado se documenta,
  no se “arregla” bajando permisos.
- Si no hay autorización para instalar herramientas, este documento queda como propuesta.

## 3. Preparar una base desechable

Desde la raíz del repositorio:

```bash
mkdir -p /tmp/yunta-api-verify
cd app/backend
```

Si existe `data/demo.sqlite` y se quiere una copia:

```bash
cp data/demo.sqlite /tmp/yunta-api-verify/demo.sqlite
```

Si se prefiere una base limpia (recomendado), reiniciar el escenario sintético:

```bash
DATABASE_PATH=/tmp/yunta-api-verify/demo.sqlite \
DEMO_MODE=true \
DEMO_ACCESS_CODE="$DEMO_ACCESS_CODE" \
DEMO_PASSWORD_CONTRATISTA="$DEMO_PASSWORD_CONTRATISTA" \
DEMO_PASSWORD_TRABAJADOR="$DEMO_PASSWORD_TRABAJADOR" \
DEMO_PASSWORD_TRABAJADOR2="$DEMO_PASSWORD_TRABAJADOR2" \
DEMO_PASSWORD_REVISOR="$DEMO_PASSWORD_REVISOR" \
.venv/bin/python -m yunta.demo --db /tmp/yunta-api-verify/demo.sqlite reset --yes
```

`reset` exige `DEMO_MODE=true`, una base llamada `demo.sqlite` y `--yes`. Sin `DEMO_ACCESS_CODE` de 16 o
más caracteres no se crean códigos D16; sin passwords no se crean usuarios. La CLI genera los passwords
faltantes y los imprime una vez.

## 4. Levantar el backend

En otra terminal, desde `app/backend`:

```bash
DATABASE_PATH=/tmp/yunta-api-verify/demo.sqlite \
DEMO_MODE=true \
DEMO_ACCESS_CODE="$DEMO_ACCESS_CODE" \
.venv/bin/python -m uvicorn yunta.main:app --port 8000
```

Comprobar que responde:

```bash
curl -fsS http://127.0.0.1:8000/api/salud
```

### 4.1 Login con cookie

El flujo principal es usuario/contraseña. Guardar la cookie en un archivo temporal y reutilizarla:

```bash
curl -fsS -c /tmp/yunta-api-verify/cookies.txt \
  -H 'Content-Type: application/json' \
  -H 'Origin: http://127.0.0.1:8000' \
  -d '{"username":"contratista","password":"'"$DEMO_PASSWORD_CONTRATISTA"'"}' \
  http://127.0.0.1:8000/api/auth/login

curl -fsS -b /tmp/yunta-api-verify/cookies.txt \
  http://127.0.0.1:8000/api/auth/me
```

Para el trabajador, repetir el login en otro archivo de cookies con `trabajador` y
`DEMO_PASSWORD_TRABAJADOR`. No mezclar cookies de roles en el mismo archivo. `POST /api/auth/logout`
revoca la sesión y borra la cookie. `X-Demo-Access` sigue sirviendo para pruebas automatizadas, pero no
se muestra en la web.

## 5. Guardar el contrato

```bash
curl -fsS http://127.0.0.1:8000/openapi.json \
  -o /tmp/yunta-api-verify/openapi.json
python -m json.tool /tmp/yunta-api-verify/openapi.json > /dev/null
```

Si el segundo comando falla, el OpenAPI no es JSON válido: detenerse y corregir antes de seguir.

## 6. Lint del OpenAPI (opcional)

Requiere Node/npm. No se instala nada permanente con `npx`:

```bash
npx --yes @redocly/cli lint /tmp/yunta-api-verify/openapi.json
```

Registrar errores y advertencias. No “corregir” el OpenAPI a mano si refleja la realidad del código:
corregir el código o documentar la excepción.

## 7. Validación de comportamiento con Schemathesis

Primera pasada acotada a salud, panel, capacidades y faenas:

```bash
uvx schemathesis run http://127.0.0.1:8000/openapi.json \
  --header "X-Demo-Access: ${DEMO_ACCESS_CODE}-C" \
  --include-path-regex "^/api/(salud|capabilities|dashboard|faenas).*" \
  --max-examples 20 \
  --max-time 300 \
  --rate-limit 5/s \
  --report html \
  --report-dir /tmp/yunta-api-verify/report-contratista
```

Pasada de trabajador, solo rutas de su ámbito:

```bash
uvx schemathesis run http://127.0.0.1:8000/openapi.json \
  --header "X-Demo-Access: ${DEMO_ACCESS_CODE}-W01" \
  --include-path-regex "^/api/demo/workers/.*" \
  --max-examples 20 \
  --max-time 180 \
  --rate-limit 5/s \
  --report html \
  --report-dir /tmp/yunta-api-verify/report-trabajador
```

Pasada amplia, excluyendo webhooks y jobs para no disparar envíos externos:

```bash
uvx schemathesis run http://127.0.0.1:8000/openapi.json \
  --header "X-Demo-Access: ${DEMO_ACCESS_CODE}-C" \
  --exclude-path-regex "^/api/(webhooks|jobs).*" \
  --max-examples 30 \
  --max-time 600 \
  --rate-limit 5/s \
  --report html \
  --report-dir /tmp/yunta-api-verify/report-amplio
```

Notas:

- `uvx` descarga y ejecuta Schemathesis sin instalarlo en el proyecto. Si el equipo decide fijarlo,
  debe declararse en `requirements-dev.txt` y autorizarse.
- Schemathesis puede quitar o alterar el encabezado de autenticación para comprobar que la API rechaza
  llamadas sin credenciales; un 401/403 en ese contexto es esperado.
- Los ejemplos usan `X-Demo-Access` como atajo de prueba; el flujo web es cookie. Si se prueba la cookie,
  Schemathesis debe poder conservar el archivo de cookies entre requests.
- Los códigos de demo se derivan de `DEMO_ACCESS_CODE`; nunca pegar el secreto en la guía, en Git ni en
  un reporte.

## 8. Qué revisar en el resultado

| Señal | Interpretación | Acción |
|---|---|---|
| Error 500 | Fallo del servidor ante una entrada generada | Registrar, reproducir y corregir; no ocultar |
| Respuesta fuera de esquema | El contrato y la implementación divergen | Corregir el DTO o el documento OpenAPI |
| 401/403 en ruta que debería ser accesible con el rol usado | Autenticación o ámbito mal aplicado | Revisar `CookieSession`/`DemoAccess`, rol y tenant |
| 422 en datos que el esquema declara válidos | DTO más estricto que el contrato, o generador inválido | Revisar el DTO y documentar la excepción |
| `negative_data_rejection` | La API acepta datos que debería rechazar | Revisar coerciones de Pydantic y `extra='forbid'` |
| Sin fallos, pero pocas operaciones cubiertas | Filtro demasiado estrecho | Ampliar el filtro y repetir |

Abrir `/tmp/yunta-api-verify/report-*/index.html` para ver el veredicto, las fallas y los comandos de
reproducción. El reporte es offline; no se sube al repositorio.

## 9. Registro y criterio de aceptación

Registrar en la tabla “Verificación real” del `HANDOFF.md`:

- fecha y hora;
- versión de Schemathesis o Redocly;
- comando o filtro usado;
- entorno y base (siempre desechable);
- resultado: operaciones probadas, fallas y advertencias;
- qué quedó fuera y por qué.

Se puede declarar “contrato verificado” solo si:

- el OpenAPI carga y es JSON válido;
- no hay errores 500 en las operaciones ejercitadas;
- no hay respuestas fuera de esquema en esas operaciones;
- la autenticación demo está documentada y aplicada;
- las limitaciones y operaciones no cubiertas están escritas.

Un lint exitoso o una importación en Apidog **no** cumplen este criterio: no ejecutan la aplicación.

## 10. Qué no hacer

- No apuntar a producción ni a datos reales.
- No agregar Schemathesis, Scalar, Redocly o Apidog al runtime o a CI sin autorización y ADR.
- No duplicar la lista de rutas en Markdown: enlazar `/openapi.json`.
- No presentar una importación de contrato como prueba de que la API funciona.
- No borrar ni “limpiar” fallas del reporte para que la demo se vea mejor.

## 11. Vista colaborativa opcional

Si el equipo quiere una GUI para ver y probar todas las rutas, sin reemplazar la validación:

### Apidog (requiere cuenta y autorización)

1. Crear una cuenta gratuita (hasta 4 usuarios).
2. Importar `/tmp/yunta-api-verify/openapi.json` o la URL local del OpenAPI.
3. Configurar un entorno con `base_url = http://127.0.0.1:8000` y una variable para el código
   `X-Demo-Access`; no guardar el secreto en el repositorio.
4. Usar la vista solo para explorar y compartir. La fuente de verdad sigue siendo `/openapi.json` y la
   validación real la hace Schemathesis.
5. No importar datos reales, reportes con PII ni contratos de producción.

### Scalar (autohospedado)

Scalar renderiza el mismo OpenAPI y no envía el contrato a un tercero. Agregarlo al frontend o al
backend es una dependencia nueva: requiere autorización y, si queda como parte del producto, un ADR.
