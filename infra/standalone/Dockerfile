# VOYANT v3.0.0 - Dockerfile (enterprise-hardened, multi-stage)
# Production image for Voyant API and worker.

# ---------------------------------------------------------------------------
# Stage 1: builder — install Python dependencies into a virtualenv
# ---------------------------------------------------------------------------
FROM python:3.11-slim AS builder

ENV DEBIAN_FRONTEND=noninteractive
ENV PIP_NO_CACHE_DIR=1
ENV PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /build

# System deps needed to build wheels.
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    gcc \
    g++ \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Create a virtualenv so the runtime stage can copy it cleanly.
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt .
RUN pip install --upgrade pip setuptools wheel && \
    pip install --no-cache-dir -r requirements.txt && \
    pip install --no-cache-dir --no-deps "django-mcp==0.3.1"

# Optional transcription deps (controlled by build args).
ARG VOYANT_WITH_TRANSCRIBE=0
ARG VOYANT_TORCH_DEVICE=cpu
ARG PYTORCH_INDEX_URL_CPU=
ARG PYTORCH_INDEX_URL_CUDA=
RUN if [ "${VOYANT_WITH_TRANSCRIBE}" = "1" ]; then \
      if [ "${VOYANT_TORCH_DEVICE}" = "cpu" ]; then \
        test -n "${PYTORCH_INDEX_URL_CPU}" || (echo "PYTORCH_INDEX_URL_CPU is required" && exit 1); \
        pip install --no-cache-dir --index-url "${PYTORCH_INDEX_URL_CPU}" torch; \
      elif [ "${VOYANT_TORCH_DEVICE}" = "cuda" ]; then \
        test -n "${PYTORCH_INDEX_URL_CUDA}" || (echo "PYTORCH_INDEX_URL_CUDA is required" && exit 1); \
        pip install --no-cache-dir --index-url "${PYTORCH_INDEX_URL_CUDA}" torch; \
      else \
        echo "Invalid VOYANT_TORCH_DEVICE=${VOYANT_TORCH_DEVICE}" && exit 1; \
      fi; \
      pip install --no-cache-dir openai-whisper; \
    fi

# Install Playwright browsers (Chromium only) into a shared path.
ENV PLAYWRIGHT_BROWSERS_PATH=/opt/playwright-browsers
RUN playwright install chromium

# ---------------------------------------------------------------------------
# Stage 2: runtime — slim image, non-root user, only runtime deps
# ---------------------------------------------------------------------------
FROM python:3.11-slim AS runtime

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV PATH="/opt/venv/bin:$PATH"
ENV PLAYWRIGHT_BROWSERS_PATH=/opt/playwright-browsers

# Runtime system dependencies only.
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    tesseract-ocr \
    tesseract-ocr-spa \
    tesseract-ocr-eng \
    poppler-utils \
    ffmpeg \
    default-jre-headless \
    libnss3 \
    libnspr4 \
    libatk1.0-0 \
    libatk-bridge2.0-0 \
    libcups2 \
    libdrm2 \
    libxkbcommon0 \
    libxcomposite1 \
    libxdamage1 \
    libxfixes3 \
    libxrandr2 \
    libgbm1 \
    libasound2 \
    && rm -rf /var/lib/apt/lists/*

# Copy the virtualenv and Playwright browsers from the builder.
COPY --from=builder /opt/venv /opt/venv
COPY --from=builder /opt/playwright-browsers /opt/playwright-browsers

# Create non-root user.
RUN groupadd --gid 1000 voyant && \
    useradd --uid 1000 --gid 1000 --create-home --shell /bin/bash voyant

WORKDIR /app

# Copy application code.
COPY manage.py ./manage.py
COPY apps/ ./apps/
COPY admin/ ./admin/
COPY voyant_project/ ./voyant_project/

# Ensure Playwright browsers are available (installed in builder venv).
# If not present, install at runtime (best-effort).
RUN chown -R voyant:voyant /app /opt/venv /opt/playwright-browsers

USER voyant

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:8000/healthz || exit 1

CMD ["uvicorn", "voyant_project.asgi:application", "--host", "0.0.0.0", "--port", "8000"]