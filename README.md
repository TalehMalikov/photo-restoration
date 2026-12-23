# Photo Restoration Service

[![CI](https://github.com/TalehMalikov/photo-restoration/actions/workflows/ci.yml/badge.svg)](https://github.com/TalehMalikov/photo-restoration/actions/workflows/ci.yml)

**Live site: https://restore.tmalikov.com** (the restorer and the system design; the full AWS system below runs locally)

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

## The public website

`web/` is a small Next.js site for Vercel. Visitors restore their own photos with the
same restorer, running as one Python function (`web/api/restore.py`), and can read the
system design. It has no accounts, queue or archive, and it stores no photos.

```
cd web
npm install
pip install -r requirements.txt
python api/restore.py      # the restore function, on port 8010
npm run dev                # in a second terminal: http://localhost:3000
```

To deploy, import this repository on Vercel and set the root directory to `web`.
It needs no environment variables.

The example photo is [Jack Whinery and his family](https://www.loc.gov/item/2017877757/)
(Library of Congress, FSA/OWI Collection), with damage added for the demonstration.

## What the restorer does

`docker/restorer/restore.py` uses classical image processing (OpenCV): it
inpaints thin scratches and dust, removes noise, corrects faded colour and lifts
contrast. It does not rebuild missing faces or large tears. The worker runs it as
a command, so a model-based tool can replace it without touching the services.

## Sign-in and security

- Identity signs users in with OAuth2 (Globus Auth) and issues a signed, HTTP-only session cookie. The APIs verify it and never trust a user ID sent by the client.
- Webhooks accept only messages signed by SNS and sent from the expected topic.
- Profiles can be read only by their owner, or by a service acting for them.

## Not finished

- **AWS:** `infra/deploy.sh` is ready, but the system has not been deployed from this repo yet.
- **Paying for Premium:** the Billing API works with Stripe tokens, but the web page has no checkout form.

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
S3 announcing a finished Glacier retrieval (ADR-004, ADR-006). Not drawn: Notification and
the Archive Webhook also call Identity's profile API like Restoration does — all three
fail safe rather than trust a client-supplied role.*

`shared_kernel/` — shared IDs/errors (`JobId`, `UserId`). `common/` — shared
infrastructure utilities (AWS clients, config, logging).

## AWS services

S3 (including the Glacier storage class), DynamoDB, RDS/Postgres, SNS/SQS, Lambda, SES, EventBridge Scheduler,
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
web/                   # public website for Vercel
main.py                # runs all five services as one process (local/demo only)
```
