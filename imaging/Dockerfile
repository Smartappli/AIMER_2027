FROM ghcr.io/astral-sh/uv:0.13.13 AS uv
FROM python:3.15.2-slim-trixie AS base
COPY --from=uv /uv /usr/local/bin/uv
ENV PATH="/app/.venv/bin:$PATH" NO_ALBUMENTATIONS_UPDATE=1 YOLO_OFFLINE=true YOLO_CONFIG_DIR=/tmp/ultralytics OMP_NUM_THREADS=2
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0t64 libgomp1 && rm -rf /var/lib/apt/lists/*
WORKDIR /app

FROM base AS dependencies
ENV UV_NO_CACHE=1 UV_CONCURRENT_BUILDS=1 UV_CONCURRENT_DOWNLOADS=4
RUN apt-get update && apt-get install -y --no-install-recommends build-essential && rm -rf /var/lib/apt/lists/*
COPY pyproject.toml uv.lock ./
ARG WITH_RAG=0
ARG WITH_MLFLOW=0
RUN set -eu; set --; \
    if [ "$WITH_RAG" = 1 ]; then set -- "$@" --extra rag; fi; \
    if [ "$WITH_MLFLOW" = 1 ]; then set -- "$@" --extra tracking-server; fi; \
    uv sync --locked --no-dev --no-install-project "$@"

FROM base
COPY --from=dependencies /app/.venv /app/.venv
COPY workshop_ml workshop_ml
COPY evidence evidence
COPY tools/refresh_literature.py tools/refresh_literature.py
CMD ["python","-m","workshop_ml.worker"]
