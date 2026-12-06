# Imagen del MVP (ADR 0003, D22 y D23). Incluye backend y voice/ como biblioteca interna
# (sin montar /api/voice/* ni /static/audio). La etapa de Node para app/web se agrega cuando proceda.
FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATABASE_PATH=/data/demo.sqlite \
    DEMO_MODE=true \
    VOICE_ENABLED=false \
    CHANNEL_MODE=simulated

WORKDIR /srv
COPY app/backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY app/backend/yunta ./yunta
COPY voice ./voice

# Railway define PORT. IPv4: con "::" Uvicorn llama a asyncio.create_server, que fija IPV6_V6ONLY,
# y el dominio público de Railway respondió 502 (2026-12-06).
CMD ["sh", "-c", "exec uvicorn yunta.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
