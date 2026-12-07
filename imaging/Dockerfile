FROM ghcr.io/astral-sh/uv:0.13.13 AS uv
FROM python:3.12-slim-trixie
COPY --from=uv /uv /usr/local/bin/uv
ENV PATH="/app/.venv/bin:$PATH" NO_ALBUMENTATIONS_UPDATE=1 YOLO_OFFLINE=true YOLO_CONFIG_DIR=/tmp/ultralytics OMP_NUM_THREADS=2
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0t64 libgomp1 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY pyproject.toml uv.lock ./
ARG WITH_SYFT=0
RUN if [ "$WITH_SYFT" = 1 ]; then uv sync --locked --no-dev --no-install-project --extra syft; else uv sync --locked --no-dev --no-install-project; fi
COPY atelier_ml atelier_ml
COPY evidence evidence
CMD ["python","-m","atelier_ml.worker"]
