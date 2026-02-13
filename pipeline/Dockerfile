# NHL Coaching Pipeline - Cloud Run Job
FROM python:3.11-slim

WORKDIR /app

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

COPY pyproject.toml .
RUN uv sync --frozen --no-dev --no-install-project

COPY src/ src/
RUN uv sync --frozen --no-dev

ENV PYTHONPATH=/app/src

CMD ["uv", "run", "python", "-m", "nhl_coaching_pipeline.main"]
