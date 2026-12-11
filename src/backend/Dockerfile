FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim

WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PATH="/app/.venv/bin:$PATH"

# dependencies first, so that a code change does not reinstall them
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project

COPY . .
RUN uv sync --frozen --no-dev

EXPOSE 8000
# brings the database up to date, then starts the API
#CMD ["sh", "-c", "alembic upgrade head && fastapi run --host 0.0.0.0 --port 8000"]

CMD ["sh", "-c", "python src/app/utils/vital_signs/intellipy-main/sim/server.py & SIMULATOR_PID=$!; trap 'kill $SIMULATOR_PID 2>/dev/null || true' EXIT; alembic upgrade head && fastapi run --host 0.0.0.0 --port 8000"]
