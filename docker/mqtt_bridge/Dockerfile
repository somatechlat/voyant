# =============================================================================
# Voyant MQTT -> HTTP ingest bridge
# =============================================================================
# Context must be the repository root (docker compose build context: ../..).
# =============================================================================
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY docker/mqtt_bridge/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY docker/mqtt_bridge/bridge.py /app/bridge.py

# Non-root runtime user; secrets are mounted readable at /run/secrets.
RUN useradd --system --uid 10001 --home /app bridge \
    && chown -R bridge:bridge /app
USER bridge

HEALTHCHECK --interval=30s --timeout=5s --retries=3 --start-period=30s \
    CMD ["python", "/app/bridge.py", "--healthcheck"]

CMD ["python", "/app/bridge.py"]
