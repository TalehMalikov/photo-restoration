# Photo Restoration Service

[![CI](https://github.com/TalehMalikov/photo-restoration/actions/workflows/ci.yml/badge.svg)](https://github.com/TalehMalikov/photo-restoration/actions/workflows/ci.yml)

Cloud-native photo restoration service on AWS — five independently deployable
microservices (DDD + Clean Architecture). Users upload old photos,
track each job, compare and download the restored version, and manage a Free/Premium subscription.

## Status

- All 5 services built across domain/application/infrastructure/presentation layers
- Unit tests (in-memory fakes) + integration tests (moto + real Postgres) — `services/*/tests/`
- Terraform IaC for AWS, `docker-compose.yml` for local containers, `main.py` for a single local process
- CI runs the full test suite (with a Postgres service container) + `terraform validate`

## Run it

**One process, locally:**
```
pip install -e ".[dev,restorer]"
uvicorn main:app --reload
python -m services.restoration.presentation.worker.restoration_worker   # separate process, with RESTORER_COMMAND="python docker/restorer/restore.py"
```
Visit `/docs` for the combined OpenAPI UI. Needs the same env vars the deployed
services do — see `infra/README.md`.

**In containers (no AWS account needed):**
```
docker compose up --build
```
Then open http://localhost:8001/app and choose a photo. Details and
limitations: `docker/README.md`.

## What the restorer does

`docker/restorer/restore.py` uses classical image processing (OpenCV): it
inpaints thin scratches and dust, removes noise, corrects faded colour and lifts
contrast. It does not rebuild missing faces or large tears. The worker runs it as
a command, so a model-based tool can replace it without touching the services.

## Not finished

- **Sign-in:** the API trusts an `X-User-Id` header, and the web page makes up an ID per browser. Don't expose it publicly like this.
- **AWS:** the Terraform has not been applied from this repo.

## Architecture

Five bounded contexts, each the same layering:
```
services/<name>/
├── domain/           # entities, value objects, repository ports — no framework/AWS code
├── application/      # use cases, outbound ports
├── infrastructure/   # AWS/Stripe/Globus adapters
├── presentation/     # FastAPI routes, SQS workers, Lambda handlers
└── tests/
```

| Service | Responsibility |
|---|---|
| `restoration` | photo upload, size limits, restoration, status tracking, web page |
| `data_lifecycle` | archive to Glacier, thaw/restore |
| `notification` | completion emails |
| `identity` | auth (Globus), user roles |
| `billing` | subscriptions (Stripe) |

Services communicate via SNS/SQS (choreography), matching the real deployment
topology (one ECS Fargate service per deployable, standalone webhooks, one Lambda).

![photo restoration architecture diagram](docs/architecture/diagram.svg)

*Dashed orange arrows: EventBridge Scheduler firing after the retention window, and
Glacier's retrieval-complete notification (see ADR-004). Not drawn: Notification and
the Archive Webhook also call Identity's profile API like Restoration does — all three
fail safe rather than trust a client-supplied role.*

`shared_kernel/` — shared IDs/errors (`JobId`, `UserId`). `common/` — shared
infrastructure utilities (AWS clients, config, logging).

## AWS services

S3, DynamoDB, Glacier, RDS/Postgres, SNS/SQS, Lambda, SES, EventBridge Scheduler,
ECS Fargate, Secrets Manager.

## Tech stack

Python, FastAPI, boto3, OpenCV, pytest, Terraform.

## Repo layout

```
docs/architecture/   # ADRs and diagrams
infra/                # Terraform IaC
docker/               # per-service Dockerfiles + docker-compose docs
common/               # shared infrastructure utilities
shared_kernel/         # shared identifiers and errors
services/              # the five bounded contexts
main.py                # runs all five services as one process (local/demo only)
```
