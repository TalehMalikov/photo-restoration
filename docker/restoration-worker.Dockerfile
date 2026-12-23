# restoration-worker.Dockerfile
#
# Image for the Restoration worker deployable (matches restoration-worker
# in infra/compute.tf). It's an SQS-polling loop with no HTTP surface,
# so unlike the other seven images this one has no EXPOSE/ALB target.
# Build from the repo root:
#   docker build -f docker/restoration-worker.Dockerfile -t restoration-worker .
#
# Author: Taleh Malikov
##

FROM python:3.13-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential libpq-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY pyproject.toml ./
COPY common ./common
COPY shared_kernel ./shared_kernel
COPY services ./services

RUN pip install --no-cache-dir -e ".[restorer]"

# The restorer itself, at the path RESTORER_COMMAND's default expects.
# Only this image needs it (and OpenCV).
COPY docker/restorer/restore.py ./restore.py

CMD ["python", "-m", "services.restoration.presentation.worker.restoration_worker"]
