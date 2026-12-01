# syntax=docker/dockerfile:1.7
# FastAPI + Playwright (Chromium). Build context: repository root.

FROM mcr.microsoft.com/playwright/python:v1.49.1-noble

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=0 \
    ALLOWLIST_PATH=/app/config/allowed_hosts.yaml \
    DATABASE_PATH=/data/agent_tasks.db \
    SNAPSHOT_OUTPUT_DIR=/data/snapshots \
    HEADLESS=true

WORKDIR /app/services/agent

COPY services/agent/pyproject.toml services/agent/README.md ./
COPY services/agent/app ./app
COPY config /app/config

RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --upgrade pip && \
    pip install .

RUN mkdir -p /data/snapshots

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=90s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=5)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]