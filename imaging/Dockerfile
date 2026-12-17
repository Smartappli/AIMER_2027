FROM ghcr.io/astral-sh/uv:0.13.17 AS uv
FROM golang:1.27.5-trixie AS secure-aggregation
WORKDIR /src
COPY secureagg/go.mod secureagg/go.sum ./
ARG AIMER_BUILD_CA_SHA256
RUN --mount=type=bind,source=tools/build_ca.sh,target=/build-ca.sh \
    --mount=type=secret,id=aimer_build_ca \
    --mount=type=tmpfs,target=/run/aimer-tls \
    . /build-ca.sh && go mod download
COPY secureagg/*.go ./
RUN --mount=type=bind,source=tools/build_ca.sh,target=/build-ca.sh \
    --mount=type=secret,id=aimer_build_ca \
    --mount=type=tmpfs,target=/run/aimer-tls \
    . /build-ca.sh && go test -mod=readonly ./... && CGO_ENABLED=0 go build -mod=readonly -trimpath -o /aimer-fhe .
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
ARG TORCH_ACCELERATOR=cpu
ARG AIMER_BUILD_CA_SHA256
RUN --mount=type=bind,source=tools/build_ca.sh,target=/build-ca.sh \
    --mount=type=secret,id=aimer_build_ca \
    --mount=type=tmpfs,target=/run/aimer-tls \
    . /build-ca.sh; set --; \
    if [ "$WITH_RAG" = 1 ]; then set -- "$@" --extra rag; fi; \
    if [ "$WITH_MLFLOW" = 1 ]; then set -- "$@" --extra tracking-server; fi; \
    uv sync --locked --no-dev --no-install-project "$@"; \
    if [ "$TORCH_ACCELERATOR" != cpu ]; then \
        case "$TORCH_ACCELERATOR" in xpu|cu[0-9][0-9][0-9]|rocm[0-9].[0-9]*) ;; *) exit 2 ;; esac; \
        torch_version=$(.venv/bin/python -c 'from importlib.metadata import version; print(version("torch").split("+")[0])'); \
        vision_version=$(.venv/bin/python -c 'from importlib.metadata import version; print(version("torchvision").split("+")[0])'); \
        uv pip install --python .venv/bin/python --index "https://download.pytorch.org/whl/$TORCH_ACCELERATOR" \
            --default-index https://pypi.org/simple "torch==$torch_version+$TORCH_ACCELERATOR" "torchvision==$vision_version+$TORCH_ACCELERATOR"; \
    fi

FROM dependencies AS document-dependencies
RUN --mount=type=bind,source=tools/build_ca.sh,target=/build-ca.sh \
    --mount=type=secret,id=aimer_build_ca \
    --mount=type=tmpfs,target=/run/aimer-tls \
    . /build-ca.sh && uv sync --locked --no-dev --no-install-project --extra rag --extra document-indexing

FROM base AS runtime
RUN --mount=type=bind,source=tools/check_debian_runtime.sh,target=/check-runtime.sh \
    apt-get update && DEBIAN_FRONTEND=noninteractive apt-get -y upgrade \
    && sh /check-runtime.sh && rm -rf /var/lib/apt/lists/*

FROM runtime AS code
COPY workshop_ml workshop_ml
COPY langchain_scientific_literature langchain_scientific_literature
COPY evidence evidence
COPY tools/refresh_literature.py tools/refresh_literature.py
# Knowledge and the document indexer read these files as an unprivileged user.
RUN chmod -R u=rwX,go=rX workshop_ml langchain_scientific_literature evidence tools

FROM runtime AS document-indexer
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-eng tesseract-ocr-fra tesseract-ocr-nld tesseract-ocr-deu tesseract-ocr-osd && rm -rf /var/lib/apt/lists/*
ENV DOCLING_ARTIFACTS_PATH=/opt/docling HF_HUB_OFFLINE=1 HF_HOME=/tmp/huggingface XDG_CACHE_HOME=/tmp/docling-cache OMP_THREAD_LIMIT=2 OPENBLAS_NUM_THREADS=1
ADD --chmod=0444 --checksum=sha256:00333a43451945aaf89db8ca9c0a17e75d1537c17db60fdb91aa95f4c7929e0c https://huggingface.co/docling-project/docling-layout-heron/resolve/8f39ad3c0b4c58e9c2d2c84a38465abf757272d8/model.safetensors /opt/docling/docling-project--docling-layout-heron/model.safetensors
ADD --chmod=0444 --checksum=sha256:fdea30805ce2f5666b147fca941dcdd27ad468e27d6ed21902207d3da056a97d https://huggingface.co/docling-project/docling-layout-heron/resolve/8f39ad3c0b4c58e9c2d2c84a38465abf757272d8/config.json /opt/docling/docling-project--docling-layout-heron/config.json
ADD --chmod=0444 --checksum=sha256:cd38cd59999e7a95d68e487fbe5132df3d4e5c32a0836add57e6126ba0c4eaf1 https://huggingface.co/docling-project/docling-layout-heron/resolve/8f39ad3c0b4c58e9c2d2c84a38465abf757272d8/preprocessor_config.json /opt/docling/docling-project--docling-layout-heron/preprocessor_config.json
ADD --chmod=0444 --checksum=sha256:2a7d6c924b3cd12fb99a09280ca9c33a89c5d60b93253617d2e088c1a40374d9 https://huggingface.co/docling-project/docling-models/resolve/fc0f2d45e2218ea24bce5045f58a389aed16dc23/model_artifacts/tableformer/accurate/tableformer_accurate.safetensors /opt/docling/docling-project--docling-models/model_artifacts/tableformer/accurate/tableformer_accurate.safetensors
ADD --chmod=0444 --checksum=sha256:984e122ceb8ccf84d84c9d2882f6f2302a44b4f1e577babd6289892c36f3cffd https://huggingface.co/docling-project/docling-models/resolve/fc0f2d45e2218ea24bce5045f58a389aed16dc23/model_artifacts/tableformer/accurate/tm_config.json /opt/docling/docling-project--docling-models/model_artifacts/tableformer/accurate/tm_config.json
RUN chmod -R a+X /opt/docling
COPY --from=document-dependencies /app/.venv /app/.venv
COPY --from=code /app/workshop_ml /app/workshop_ml
COPY --from=code /app/langchain_scientific_literature /app/langchain_scientific_literature
COPY --from=code /app/evidence /app/evidence
USER 65532:65532
CMD ["python","-m","workshop_ml.pdf_enrichment","--watch"]

FROM code AS workshop
COPY --from=secure-aggregation /aimer-fhe /usr/local/bin/aimer-fhe
COPY --from=dependencies /app/.venv /app/.venv
CMD ["python","-m","workshop_ml.worker"]
