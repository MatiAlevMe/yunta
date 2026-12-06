# syntax=docker/dockerfile:1
# Imagen del MVP (ADR 0003, D22 y D23): un solo contenedor sirve la API y la UI compilada.
# `voice/` viaja como biblioteca interna; /api/voice/* y /static/audio no se montan.
#
# La UI se compila en un stage Node y se copia a /srv/web. `VITE_API_MODE` se fija en build.
# Por defecto `http` para la demo conectada al Core; para el prototipo mock:
#   docker build --build-arg VITE_API_MODE=mock -t yunta .
# En Railway, una variable de servicio `VITE_API_MODE` se inyecta como build arg si está declarada.

FROM node:22-slim AS web
WORKDIR /web
COPY app/web/package.json app/web/package-lock.json ./
RUN npm ci
COPY app/web/ ./
ARG VITE_API_MODE=http
ENV VITE_API_MODE=$VITE_API_MODE
RUN npm run build

FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATABASE_PATH=/data/demo.sqlite \
    DEMO_MODE=true \
    VOICE_ENABLED=false \
    CHANNEL_MODE=simulated \
    TRANSLATION_ENABLED=false \
    CROMA_ENABLED=false \
    SESSION_COOKIE_SECURE=true \
    SESSION_TTL_HOURS=168 \
    OPTIMIZED_WAVES_ENABLED=false \
    WHAT_IF_APPLY_ENABLED=false \
    LLM_ENABLED=false \
    BACKGROUND_JOBS_ENABLED=false \
    PYTHONPATH=/srv:/srv/optimization \
    WEB_DIST=/srv/web

WORKDIR /srv
COPY app/backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY app/backend/yunta ./yunta
COPY voice ./voice
COPY optimization ./optimization
COPY --from=web /web/dist ./web
RUN mkdir -p /data

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.getenv(\"PORT\", \"8000\")}/api/ready', timeout=3)"

# Railway define PORT. IPv4: con "::" Uvicorn llama a asyncio.create_server, que fija IPV6_V6ONLY,
# y el dominio público de Railway respondió 502 (2026-12-06).
CMD ["sh", "-c", "exec uvicorn yunta.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
