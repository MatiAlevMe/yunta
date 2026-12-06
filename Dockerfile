# Imagen del MVP (ADR 0003, D22). Por ahora solo el backend; la etapa de Node que compila
# app/web se agrega cuando exista el frontend.
FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATABASE_PATH=/data/demo.sqlite \
    DEMO_MODE=true

WORKDIR /srv
COPY app/backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY app/backend/yunta ./yunta

# Railway define PORT. "::" sigue la guía de FastAPI de Railway.
CMD ["sh", "-c", "exec uvicorn yunta.main:app --host :: --port ${PORT:-8000}"]
