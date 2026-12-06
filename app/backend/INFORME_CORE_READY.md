# Informe de cierre — Backend Core

**Fecha:** 2026-12-06 · **Árbol:** `f9332cb63ffbfdee98a464015c48699f227ab5bb`
**Alcance:** P0 de coordinación de cupos (ADR 0002, 0003 y 0004), etapas 0–2 de
`docs/work/mvp-cuadrillas/backend/INTEGRACION_BACKEND.md`.
**Naturaleza:** verificación local del Core. No acredita canal real, piloto, impacto ni release.

## Veredicto

**READY** para conectar funciones y frontend al Core, con los límites de la sección 5.

La puerta C01–C24 se ejecutó sin red externa ni credenciales y sin fallos. Los tests de proveedores
vivos, UI y hosting son puertas de sus propias funciones o del release, no del Core conectable.

## Entorno

| Dato | Valor |
|---|---|
| Python | 3.14.6 |
| SQLite | 3.50.4 |
| pytest | 9.2.0 |
| Sistema | macOS (Darwin), sin Docker activo |
| Dependencias | `pip check` sin conflictos; `tzdata==2026.6` autorizado |

## Comandos y códigos de salida

| Comando | Código | Resultado |
|---|---:|---|
| `cd app/backend && .venv/bin/python -m pytest -q tests` | 0 | 65 pasan, 1 aviso de obsolescencia de Starlette |
| `python -m pytest --collect-only -q tests` | 0 | 65 pruebas recolectadas |
| `python -m compileall -q yunta examples` | 0 | Compila sin errores |
| `python -m yunta.demo --db <demo.sqlite> reset --yes` | 0 | Fixtures sintéticos y época nueva |
| `python -m yunta.demo --db <demo.sqlite> smoke` | 0 | `{"estado": "OK", "violaciones": []}` |
| `python -m yunta.demo --db <demo.sqlite> inspect` | 0 | 1 tenant, 9 trabajadores, 2 faenas, hash lógico |
| `gitleaks detect --no-git --source app/backend` | 0 | Sin hallazgos |
| `python -m pip check` | 0 | Sin dependencias rotas |

## Puerta C01–C24

| ID | Caso | Prueba | Resultado |
|---|---|---|---|
| C01 | Arranque, reinicio, migraciones repetidas | `test_migrations.py` | Pasa: 4 migraciones, segunda aplicación `[]`, checksum alterado aborta |
| C02 | Worker, faena, publicación y panel | `test_c02_crear_trabajador_faena_publicar_y_panel` | Pasa: términos, versión y `terms_hash` persistidos |
| C03 | 2 cupos, 3 aceptaciones, 20 repeticiones | `test_c03_tres_aceptaciones_concurrentes` | Pasa: siempre 2 confirmadas, 1 en espera, 0 sobrecupos |
| C04 | A y B superpuestas | `test_c04_doble_compromiso_y_turno_adyacente` | Pasa: 1 confirmada, 1 bloqueada; turno adyacente permitido |
| C05 | SQL directo inválido | `test_invariants.py` | Pasa: I1–I8 rechazan; rollback completo |
| C06 | Idempotencia y clave reutilizada | `test_runtime.py` | Pasa: mismo resultado; otra carga 409; un evento |
| C07 | Expiración, cutoff y silencio | `test_c07_expiracion_cutoff_y_sin_confirmacion_por_silencio` | Pasa: sin confirmación indebida; espera conservada |
| C08 | Cancelación duplicada y recovery | `test_c08_recuperacion_fifo_una_sola_oferta_y_reemplazo` | Pasa: una vacante, una oferta activa, avance FIFO |
| C09 | Plaza llena durante recovery | `test_c09_plaza_llenada_por_otra_via_cierra_la_vacante` | Pasa: vacante `CLOSED`, sin doble conteo |
| C10 | Fallo tras commit y reinicio | `test_c10_outbox_sobrevive_al_reinicio_y_se_procesa_una_vez` | Pasa: outbox persistente, un despacho |
| C11 | Envío ambiguo y callbacks tardíos | `test_c11_envio_ambiguo_no_confirma_ni_reintenta_a_ciegas` | Pasa: `UNKNOWN`, sin reintento ciego |
| C12 | Auth, tenant ajeno, actor falso | `test_api_security.py` | Pasa: 401/403/404/422; sin fuga |
| C13 | Skill desconocida y perfil obsoleto | `test_c13_compatibilidad_explicita_y_version_de_perfil` | Pasa: razones y conflicto de versión |
| C14 | Llegada repetida y época anterior | `test_c14_llegada_repetida_epoca_anterior_y_duplicado` | Pasa: una llegada, conflicto visible |
| C15 | Reset desde estados sucios y base no demo | `test_c15_reset_desde_estados_sucios_y_base_no_demo` | Pasa: mismo hash, época nueva, `real.sqlite` rechazada |
| C16 | País `lab`, UTC, DST y XTS | `test_country_packs.py` | Pasa: +13/+12, `XTS`, `en-US`; sin hardcode de Chile |
| C17 | Puertos reemplazables | `test_c17_puertos_reemplazables_sin_autoaceptar` | Pasa: adaptadores intercambiables; enviar no confirma |
| C18 | Capacidades deshabilitadas y timeout | `test_c18_capacidades_deshabilitadas_timeout_y_resultado_invalido` | Pasa: error tipado, Core operativo |
| C19 | OpenAPI y errores | `test_c19_*` | Pasa: IDs únicos, auth documentada, futuras separadas |
| C20 | E2E de dos faenas | `test_c20_recorrido_vertical_dos_faenas` | Pasa: confirmación, no viaje, cancelación, reemplazo, llegada y panel |
| C21 | Seguridad del módulo de voz | `test_c21_voz_y_static_audio_no_estan_montados` | Pasa: `/api/voice/*` y `/static/audio` responden 404 |
| C22 | Cambio de condiciones con compromisos | `test_c22_cambios_materiales_y_capacidad_con_compromisos` | Pasa: bloqueo o versión nueva |
| C23 | Transporte compartido | `test_c23_transporte_compartido_no_excede_recurso` | Pasa: no excede asientos |
| C24 | Extensión externa | `test_c24_*` | Pasa: registro sin tocar tablas; incompatible rechazado |

## Límites y no verificado

1. **Canal real de WhatsApp no implementado ni probado.** Solo existe el adaptador simulado rotulado.
   C10/C11 prueban el contrato del outbox, no un proveedor vivo.
2. **CSRF no aplica a esta demo** porque no usa cookies: la sesión va en `X-Demo-Access`. Si se cambia a
   cookies, C12 requiere una prueba nueva.
3. **C15 no abre una base de producción real**; verifica que se rechaza un archivo con otro nombre. No se
   probó contra una base con datos reales.
4. **Build Docker de esta rama no ejecutado** en esta sesión; la imagen compiló antes en Railway con el
   backend mínimo.
5. **Frontend no conectado.** `app/web/` sigue en modo mock; la guía de integración describe cómo
   conectarlo.
6. **`optimization/` no integrado al Core.** El puerto existe; el modo `OPTIMIZED_WAVES` sigue
   deshabilitado (ADR 0004 D7).
7. **F02–F16 no implementadas.** Están como capacidades deshabilitadas y funciones futuras separadas.

## Reproducción

```bash
cd app/backend
python -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q tests
DEMO_MODE=true .venv/bin/python -m yunta.demo --db data/demo.sqlite reset --yes
DEMO_MODE=true .venv/bin/python -m yunta.demo --db data/demo.sqlite smoke
```
