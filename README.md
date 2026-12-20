# 🌾 Yunta

> **Coordinación de cupos y recuperación de cuadrillas agrícolas.** Confirma quién tiene cupo antes de
> viajar, evita dobles compromisos entre faenas y recupera una vacante cuando alguien cancela. Chat en
> vivo, lista de espera y registro de llegada sin señal.

[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=for-the-badge&logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)](https://sqlite.org/)

[![Ver demo de Yunta](https://img.youtube.com/vi/mwQJbz66ntA/maxresdefault.jpg)](https://youtu.be/mwQJbz66ntA)

Yunta es un proyecto abierto de investigación y experimentación sobre agentes de IA para industrias
esenciales y desatendidas. Su primer MVP coordina cupos de cuadrillas agrícolas: un contratista convoca,
cada trabajador confirma antes de viajar y la vacante se recupera cuando alguien cancela.

## 🔗 Enlaces

- 🚀 **Demo en vivo:** [yunta-production.up.railway.app](https://yunta-production.up.railway.app/)
- 🎬 **Video demo:** [youtu.be/mwQJbz66ntA](https://youtu.be/mwQJbz66ntA)
- 📊 **Presentación:** [matialevme.github.io/yunta-pitch](https://matialevme.github.io/yunta-pitch/)
- 🏗️ **Arquitectura:** [gitdiagram.com/matialevme/yunta](https://gitdiagram.com/matialevme/yunta)
- 🔎 **Índice de código:** [gitingest.com/matialevme/yunta](https://gitingest.com/matialevme/yunta)
- 📚 **Documentación:** [docs/README.md](docs/README.md)

## 📌 El problema

En temporada, la coordinación de cupos vive en llamadas, audios y mensajes dispersos. El resultado son
personas que viajan sin cupo, faenas que quedan incompletas y reemplazos que nadie alcanza a avisar. Un
portal de empleo no resuelve eso: el problema no es publicar la vacante, sino confirmar quién va, evitar
que una persona quede comprometida en dos faenas y cubrir a tiempo una cancelación.

## 💡 La solución

Yunta convierte ese intercambio en un flujo operativo verificable: oferta, aceptación explícita, lista de
espera, recuperación de la vacante y llegada en terreno. El contratista ve el estado real de cada faena;
el trabajador sabe si tiene cupo antes de salir. Todo ocurre en la misma plataforma, con un chat en vivo
entre ambos y sin depender de WhatsApp.

## ⚡ Características

- **Cupos sin sobrecupo.** Una oferta no reserva cupo: la asignación se confirma con aceptación explícita
  y el servidor valida capacidad, versión e idempotencia.
- **Lista de espera y aviso «No viajes».** Quien no tiene cupo lo sabe antes de viajar y conserva su lugar
  en la espera, con las condiciones de la faena.
- **Recuperación de vacantes.** Una cancelación libera el cupo y se ofrece al siguiente en la lista, con
  reemplazo trazable y sin autoconfirmación.
- **Chat en vivo dentro de la plataforma.** Contratista y trabajador reciben ofertas, responden y
  coordinan en el mismo hilo, sin salir de Yunta.
- **Pasaporte Laboral y confianza.** Competencias, disponibilidad, historial y evidencia versionada;
  Proof (confirmación de presencia), evaluación bilateral y enlaces compartidos con expiración y revocación.
- **Operación en terreno.** Registro de llegada offline en cola local, sincronización idempotente,
  dashboard operacional y nómina exportable.
- **Planificación y what-if.** Escenarios de reasignación sobre snapshots inmutables con un motor de
  optimización experimental; el backend conserva la autoridad operacional.

## 🧭 Cómo funciona

| Etapa | Qué ocurre |
|---|---|
| **Convocatoria** | El contratista crea la faena, define cupos y publica ofertas a los trabajadores. |
| **Confirmación** | Cada persona acepta o rechaza. La oferta no reserva cupo hasta la aceptación explícita. |
| **Espera y recuperación** | Sin cupo, la persona recibe «No viajes» y queda en espera. Una cancelación libera la vacante y se ofrece al siguiente. |
| **Llegada** | La llegada se registra en terreno; sin señal queda pendiente y se sincroniza al recuperar conexión. |

## 🏗️ Arquitectura

| Capa | Tecnología |
|---|---|
| Frontend | React 19, Vite, TypeScript y Tailwind CSS |
| Backend | Python 3.14, FastAPI y SQLite |
| Canal | Chat web en vivo integrado al Core y al outbox |
| Agentes | Mistral con salida estructurada y fallo cerrado (opcional) |
| Optimización | `optimization/yunta_opt/`, motor puro sobre snapshots inmutables |
| Offline | Cola local y `/api/arrivals/sync` con sincronización idempotente |
| Despliegue | Railway con Docker y volumen persistente en `/data` |
| Pruebas | pytest y Playwright |

## ⚙️ Ejecución local

Requisitos: Python 3.14, Node.js 22+ y Docker (opcional).

La vía más corta es Docker, que compila la web y sirve la API en el mismo origen:

```bash
cp .env.example .env
# Completa DEMO_ACCESS_CODE y DEMO_PASSWORD_* y define DEMO_SEED_IF_EMPTY=true
docker build -t yunta .
docker run --rm -p 8000:8000 --env-file .env -e DATABASE_PATH=/data/demo.sqlite \
  -v yunta_data:/data yunta
```

La aplicación queda en `http://localhost:8000`.

Para desarrollo sin Docker, usa dos terminales:

```bash
python3.14 -m venv .venv
.venv/bin/pip install -r requirements.txt -r app/backend/requirements.txt
npm --prefix app/web install

# Terminal 1 — API
PYTHONPATH=app/backend .venv/bin/python -m uvicorn yunta.main:app --port 8000 --env-file .env

# Terminal 2 — web con proxy a la API
VITE_API_MODE=http npm --prefix app/web run dev
```

La web queda en `http://localhost:5173`. El detalle de variables, migraciones y pruebas vive en
[`app/backend/README.md`](app/backend/README.md) y [`app/web/README.md`](app/web/README.md).

## 🧪 Pruebas

```bash
DATABASE_PATH="$(mktemp -d)/demo.sqlite" .venv/bin/python -m pytest -q app/backend/tests optimization/tests tests
```

Las pruebas live de proveedores, navegador y Docker requieren credenciales y herramientas autorizadas.

## 📁 Estructura

```text
app/backend/     API, dominio, migraciones, agentes, Proof y demo CLI
app/web/         React + Vite, pantallas por rol y cola offline
optimization/    Motor matemático experimental
docs/            Contexto, decisiones, guías, knowledge y trabajo activo
tests/           Pruebas de contrato y de voz
```

## 📚 Documentación

- [`docs/README.md`](docs/README.md): mapa completo de la documentación.
- [`docs/PROJECT_CONTEXT.md`](docs/PROJECT_CONTEXT.md): propósito, límites y decisiones estables.
- [`docs/ROADMAP.md`](docs/ROADMAP.md): fases y criterios de cierre.
- [`docs/guides/demo.md`](docs/guides/demo.md): recorrido de demo, roles y límites.
- [`docs/decisions/`](docs/decisions/): ADR con contexto, alternativas y consecuencias.
- [`docs/knowledge/candidatos.md`](docs/knowledge/candidatos.md): las direcciones de producto comparadas.

## 👥 Equipo

**Equipo Track 4, cinco integrantes.** La atribución pública se mantiene por roles para no exponer datos
personales sin consentimiento.

| Rol | Responsabilidad |
|---|---|
| Producto e investigación | Problema, usuarios, evidencia, alcance y pitch |
| Agentes y datos | Herramientas, fuentes, evaluación y trazabilidad |
| Voz y canales | Audio, SMS, llamada, WhatsApp y accesibilidad |
| Frontend y offline | PWA, captura local, sincronización y experiencia de terreno |
| Integración y calidad | Contratos, revisión, pruebas end-to-end, demo y entrega |

Los nombres y perfiles se incorporarán solo si cada integrante autoriza su publicación.

## 🔒 Estado y límites

- La demo usa datos sintéticos y no contiene datos de personas reales.
- El recorrido público usa el chat web; no habilita WhatsApp ni voz.
- La acreditación externa de identidad está pendiente y Proof no reemplaza una verificación oficial.
- El login es de demostración, no autenticación de producción.
- No se declaran adopción, ahorro ni reducción de inasistencia sin un piloto medido.

## 🤝 Contribuir

Lee [`CONTRIBUTING.md`](CONTRIBUTING.md) y [`AGENTS.md`](AGENTS.md). El trabajo avanza en ramas cortas:
`develop` integra cambios verificados y `main` recibe pull requests revisados. No se publican datos
personales, credenciales, grabaciones, RUT, contactos ni información de usuarios reales.

## 📄 Licencia

MIT. Ver [`LICENSE`](LICENSE) y [`NOTICE.md`](NOTICE.md). La licencia cubre el contenido original de
Yunta; las fuentes enlazadas conservan sus propios términos y licencias.

## English summary

Yunta is an open research and experimentation project on AI agents for essential, underserved
industries. Its first MVP coordinates agricultural crew slots: confirming who has a slot before
travel, preventing double commitments, backfilling cancellations and capturing arrivals offline. The
repository includes a FastAPI backend, a React web app, a live chat channel, a labor passport with
Proof and an experimental optimization engine. MIT licensed.
