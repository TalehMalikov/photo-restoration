# restoration-api.Dockerfile
#
# Image for the Restoration API deployable (matches the restoration-api
# ECS Fargate service in infra/compute.tf). Build from the repo root:
#   docker build -f docker/restoration-api.Dockerfile -t restoration-api .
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

RUN pip install --no-cache-dir -e .

EXPOSE 8000
CMD ["uvicorn", "services.restoration.presentation.api.app:app", "--host", "0.0.0.0", "--port", "8000"]
