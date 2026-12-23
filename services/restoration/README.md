# Restoration Service

Owns the lifecycle of a restoration job from submission through completion.

## Responsibilities

- Accept a job submission, enforcing the free-tier file size limit as a domain invariant
- Persist job records and track status transitions (`PENDING` -> `RUNNING` -> `COMPLETED` / `FAILED`)
- Publish job-request events for the restorer worker to pick up
- Let users list their jobs and view job/log details

## Layout

- `domain/` — `Job` aggregate, value objects, `JobRepository` port
- `application/` — `SubmitRestorationJob`, `GetJobDetails` use cases, outbound ports
- `infrastructure/` — DynamoDB-backed repository, SNS publisher, S3 file storage
- `presentation/api/` — FastAPI routes
- `presentation/worker/` — SQS-consuming worker that restores the photo

## Collaborates with

- **Identity** — to authenticate the submitting user and check their role (free/premium)
- **Notification** — publishes a job-completed event that Notification reacts to
- **Data Lifecycle** — free-tier results become eligible for archiving after completion
