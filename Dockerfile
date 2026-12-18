# syntax=docker/dockerfile:1

# Build stage: resolve the locked environment once, then copy it forward.
FROM python:3.15-slim AS builder

COPY --from=ghcr.io/astral-sh/uv:0.9.21 /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=0

WORKDIR /app

COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-install-project --no-dev

COPY holisbot ./holisbot
RUN uv sync --frozen --no-dev


# Runtime stage: no build tools, no root, no source tree outside /app.
FROM python:3.15-slim

RUN groupadd --gid 10001 holisbot \
    && useradd --uid 10001 --gid holisbot --create-home --home-dir /app holisbot \
    && mkdir -p /app/data \
    && chown -R holisbot:holisbot /app

WORKDIR /app

COPY --from=builder --chown=holisbot:holisbot /app /app

# Which version this is and what changed, written by CI. Absent in a local build:
# pyproject.toml is only there so that the pattern always matches something.
COPY pyproject.toml release.jso[n] /app/meta/

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    HOLISBOT_APP__DB_PATH=/app/data/holisbot.db

USER holisbot

HEALTHCHECK --interval=60s --timeout=10s --start-period=20s --retries=3 \
    CMD ["python", "-m", "holisbot.health"]

ENTRYPOINT ["python", "-m", "holisbot"]
