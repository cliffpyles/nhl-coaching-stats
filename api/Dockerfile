# NHL Coaching API - Cloud Run
FROM python:3.11-slim

WORKDIR /app

# Install uv for fast dependency install
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

COPY pyproject.toml .
RUN uv sync --frozen --no-dev --no-install-project

COPY src/ src/
RUN uv sync --frozen --no-dev

ENV PYTHONPATH=/app/src
ENV PORT=8080
EXPOSE 8080

CMD ["uv", "run", "uvicorn", "nhl_coaching_api.main:app", "--host", "0.0.0.0", "--port", "8080"]
