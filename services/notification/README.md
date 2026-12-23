# Notification Service

Sends users an email when their restoration job finishes.

## Responsibilities

- React to job-completed events
- Look up the user's contact email
- Send a completion email with a link to view results/log

## Layout

- `domain/` — `NotificationRequest` value object
- `application/` — `SendJobCompletionEmail` use case, outbound ports
- `infrastructure/` — SES-backed email sender
- `presentation/webhook/` — webhook entry point triggered by job-completion notifications

## Collaborates with

- **Restoration** — the source of job-completed events
- **Identity** — to look up the recipient's email address
