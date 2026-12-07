FROM node:24-bookworm-slim AS frontend
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-fund
COPY frontend/ .
RUN npm run build

FROM python:3.13-slim-bookworm
WORKDIR /app
COPY --from=ghcr.io/astral-sh/uv:0.13.13 /uv /usr/local/bin/uv
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev
COPY backend/ backend/
COPY config/targets.example.json config/targets.render.json config/
COPY --from=frontend /build/dist frontend/dist
ENV PULSO_BIND_ADDRESS=0.0.0.0 UVICORN_PORT=8091 PYTHONUNBUFFERED=1
USER 10001
EXPOSE 8091
CMD ["/app/.venv/bin/python", "backend/serve.py"]
