# syntax=docker/dockerfile:1.7
# WeightServer v2 — serial scale + HTTP; CPU-only. Mount scale device when using real hardware.

FROM python:3.11-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    HOST=0.0.0.0 \
    PORT=8100

RUN useradd --create-home --shell /bin/bash appuser

WORKDIR /app

RUN mkdir -p /app/data && chown -R appuser:appuser /app/data

COPY requirements.txt ./
RUN python -m pip install --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

COPY app ./app

USER appuser

EXPOSE 8100

HEALTHCHECK --interval=20s --timeout=5s --start-period=15s --retries=5 \
    CMD python -c "import os,urllib.request; p=os.environ.get('PORT','8100'); urllib.request.urlopen('http://127.0.0.1:%s/health' % p, timeout=3)"

CMD ["sh", "-c", "uvicorn app.main:app --host ${HOST} --port ${PORT}"]
