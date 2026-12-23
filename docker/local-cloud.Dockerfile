# local-cloud.Dockerfile
#
# Local stack only - see docker/local_cloud/app.py. Never deployed.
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

RUN pip install --no-cache-dir -e . python-multipart

COPY docker/local_cloud ./local_cloud

EXPOSE 8000
CMD ["uvicorn", "local_cloud.app:app", "--host", "0.0.0.0", "--port", "8000"]
