FROM ghcr.io/astral-sh/uv:0.13.14 AS uv
FROM python:3.15.3-slim-trixie AS pqc
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates cmake ninja-build gcc libc6-dev libssl-dev && rm -rf /var/lib/apt/lists/*
COPY tools/build_liboqs.sh /build.sh
RUN sh /build.sh /opt/liboqs
FROM python:3.15.3-slim-trixie AS portal-runtime
RUN --mount=type=bind,source=imaging/tools/check_debian_runtime.sh,target=/check-runtime.sh \
    apt-get update && DEBIAN_FRONTEND=noninteractive apt-get -y upgrade \
    && sh /check-runtime.sh && rm -rf /var/lib/apt/lists/*
ENV UV_COMPILE_BYTECODE=1 PATH="/app/.venv/bin:$PATH"
WORKDIR /app
RUN install -d -o 65532 -g 65532 -m 0770 /run/aimer-pdf
FROM portal-runtime AS portal-dependencies
COPY --from=uv /uv /usr/local/bin/uv
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
FROM portal-runtime AS pdf-parser
RUN --mount=type=bind,from=uv,source=/uv,target=/usr/local/bin/uv \
    --mount=type=bind,source=pyproject.toml,target=/app/pyproject.toml \
    --mount=type=bind,source=uv.lock,target=/app/uv.lock \
    uv sync --locked --only-group pdf-parser --no-install-project --no-cache
COPY imaging/workshop_ml/private_pdf.py imaging/workshop_ml/pdf_text.py imaging/workshop_ml/
USER 65532:65532
CMD ["python", "-m", "imaging.workshop_ml.private_pdf"]
FROM portal-dependencies AS portal
COPY --from=pqc /opt/liboqs /opt/liboqs
ENV OQS_INSTALL_PATH=/opt/liboqs LD_LIBRARY_PATH=/opt/liboqs/lib
COPY manage.py ./
COPY AIMER2027 AIMER2027
COPY accounts accounts
COPY website website
COPY docs/avatars/assets docs/avatars/assets
COPY imaging/workshop_ml/private_pdf.py imaging/workshop_ml/descriptors.py imaging/workshop_ml/review_evidence.py imaging/workshop_ml/profile_summary.py imaging/workshop_ml/pdf_text.py imaging/workshop_ml/synthesis_format.py imaging/workshop_ml/
COPY imaging/workshop_ml/study_cards.py imaging/workshop_ml/synthesis_review.py imaging/workshop_ml/
COPY imaging/evidence/study-cards.json imaging/evidence/
COPY locale locale
RUN python manage.py collectstatic --noinput
ENV HOME=/tmp
USER 65532:65532
CMD ["granian","--interface","asgi","--host","0.0.0.0","--port","8000","--static-path-route","/static","--static-path-mount","/app/staticfiles","AIMER2027.asgi:application"]
