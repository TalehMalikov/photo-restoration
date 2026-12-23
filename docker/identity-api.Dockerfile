# identity-api.Dockerfile
#
# Image for the Identity API deployable (matches identity-api in
# infra/compute.tf). Build from the repo root:
#   docker build -f docker/identity-api.Dockerfile -t identity-api .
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
CMD ["uvicorn", "services.identity.presentation.api.app:app", "--host", "0.0.0.0", "--port", "8000"]
