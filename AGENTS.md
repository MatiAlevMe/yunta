# AGENTS.md — Yunta

Reglas para agentes que trabajan en este repositorio. **Este es el único archivo de instrucciones** y es
*evergreen*: el estado vive en los handoffs de los slugs activos y lo histórico en `CHANGELOG.md`.

## 0. Qué es este repositorio

Yunta es un repositorio público de investigación, producto y MVP para agentes de IA en industrias
esenciales y desatendidas. La dirección elegida es coordinación de cupos y recuperación de cuadrillas
agrícolas (ADR 0002); la arquitectura y el stack están en el ADR 0003.

El código vive en `app/backend` (Python/FastAPI + SQLite), `app/web` (React + Vite + TypeScript),
`optimization/` (motor matemático puro) y `voice/`. La demo usa datos sintéticos. No existe validación
con usuarios, piloto ni producto comercial: no inventar adopción, impacto ni premios. Si falta
contexto, detenerse y preguntar.

## 1. Reglas no negociables

| Regla | Detalle |
|---|---|
| **Push según rama** | En `origin` solo viven `main` y `develop`; las ramas de trabajo son locales. Integrar en `develop` requiere autorización explícita en el momento; push a `main`, publicar, crear repositorios o cambiar visibilidad también. |
| **Datos de usuarios** | Solo datos sintéticos, públicos o autorizados. Nombres, RUT, contactos y grabaciones quedan fuera de Git. |
| **Archivos ≤ 1000 líneas** | Si un documento o script supera el límite, se justifica y se divide por responsabilidad. |
| **Herramientas interactivas** | Si una herramienta espera una passphrase, pedir al usuario que la ejecute o configure un token temporal; no intentar leer credenciales. |

## 2. Stack y comandos

Stack: Python 3.14 + FastAPI + SQLite, React 19 + Vite + TypeScript, Tailwind CSS, Docker y Railway.
Los comandos completos, variables y límites viven en `README.md` y en los `README.md` de `app/`.

| Componente | Comando |
|---|---|
| Instalar | `python3.14 -m venv .venv`, `.venv/bin/pip install -r requirements.txt -r app/backend/requirements.txt` y `npm --prefix app/web install` |
| Desarrollo | `PYTHONPATH=app/backend .venv/bin/python -m uvicorn yunta.main:app --port 8000` y `VITE_API_MODE=http npm --prefix app/web run dev` |
| Pruebas | `DATABASE_PATH="$(mktemp -d)/demo.sqlite" .venv/bin/python -m pytest -q app/backend/tests optimization/tests tests` |
| Web y build | `npm --prefix app/web run typecheck`, `npm --prefix app/web run build` y `docker build -t yunta .` |

En Windows, usar `.venv\Scripts\python.exe`. Las pruebas live de proveedores, navegador y Docker
requieren credenciales y herramientas autorizadas y no se presentan como ejecutadas si faltan. Agregar
dependencias, runtime, CI o servicios externos requiere ADR aprobado en `docs/decisions/`.

## 3. Documentación

```text
Raíz: AGENTS.md · BACKLOG.md · CHANGELOG.md · CONTRIBUTING.md · README.md · SECURITY.md
docs/: README.md · PROJECT_CONTEXT.md · ROADMAP.md · plans/ · decisions/ · knowledge/ · guides/
       work/<slug>/ (PLAN.md + HANDOFF.md) · templates/ · archive/
```

Reglas:

1. Nada nuevo en la raíz de `docs/` salvo `README.md`, `PROJECT_CONTEXT.md` y `ROADMAP.md`.
2. `PLAN.md` y `HANDOFF.md` son los dos únicos archivos obligatorios de cada slug. Pueden coexistir
   varios slugs activos: cada uno declara responsable de rol y alcance en `docs/README.md`, su rama vive
   en su `PLAN.md` o `HANDOFF.md` y ningún handoff representa a los demás. `PLAN.md` ≤300 líneas y
   `HANDOFF.md` ≤175; si no cabe, el trabajo son dos slugs.
3. Especificaciones aprobadas en `docs/plans/`; decisiones duraderas en `docs/decisions/`; investigación
   reutilizable en `docs/knowledge/`, sin duplicar conclusiones.
4. `docs/archive/` está congelado. Los documentos evergreen no enlazan slugs concretos de `work/`; esas
   rutas viven en `docs/README.md`.
5. Slugs ASCII y sin datos personales innecesarios.

## 4. Git

- `main` es la rama estable y fuente pública de referencia. Está protegida: cambios mediante pull
  request revisado por otra persona y push solo con autorización explícita en el momento.
- `develop` es la rama de integración del equipo y la única rama remota de trabajo; integrar en ella
  (merge local y push) requiere autorización explícita en el momento y al hacerlo se actualiza el
  `HANDOFF.md` del slug tocado. El force-push y el borrado están prohibidos, también para
  administradores. En `origin` solo existen `main` y `develop`; una rama remota que ya exista se elimina
  tras integrar su contenido, con autorización explícita.
- El trabajo se desarrolla en ramas cortas locales desde `develop`; los hitos estables se promueven a
  `main` mediante pull request y quedan registrados en `CHANGELOG.md`. Ramas: `docs/<tema>`,
  `feat/<tema>`, `fix/<tema>` o `chore/<tema>`, en ASCII.
- Cada integrante configura su identidad local con su correo noreply de GitHub.

## 5. Privacidad y seguridad

- No commitear RUT, nombres completos, teléfonos, correos personales, direcciones, audios, fotos de
  personas, contratos, liquidaciones, datos bancarios ni información de clientes.
- Las entrevistas de validación se documentan como conclusiones agregadas y anónimas.
- No prometer afiliación con INDAP, CONAF, municipios, BNE u otra institución sin convenio verificable,
  ni presentar datos satelitales, clima, IA o scraping como validación oficial.
- Reportar vulnerabilidades según `SECURITY.md`.

## 6. Puertas de aprobación

Requieren autorización explícita, además de integrar en `develop` o publicar:

- Eliminar ramas locales o remotas.
- Agregar dependencias, runtime, CI o servicios externos.
- Publicar nombres, imágenes o voces de integrantes o usuarios.

## 7. Índice mínimo

| Documento | Para qué |
|---|---|
| `docs/PROJECT_CONTEXT.md` | propósito, arquitectura y decisiones estables |
| `docs/ROADMAP.md` | fases y criterios de cierre |
| `docs/README.md` | mapa de la documentación |
| `docs/work/<slug>/HANDOFF.md` | estado real y siguiente acción de cada trabajo activo |
| `CHANGELOG.md` | qué se publicó |
| `BACKLOG.md` | deuda y riesgos aceptados |
