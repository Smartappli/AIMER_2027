FROM ghcr.io/astral-sh/uv:0.13.13 AS uv
FROM python:3.15.2-slim-trixie
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 PATH="/app/.venv/bin:$PATH"
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY manage.py ./
COPY AIMER2027 AIMER2027
COPY accounts accounts
COPY website website
COPY locale locale
RUN python manage.py collectstatic --noinput
CMD ["granian","--interface","asgi","--host","0.0.0.0","--port","8000","--static-path-route","/static","--static-path-mount","/app/staticfiles","AIMER2027.asgi:application"]
