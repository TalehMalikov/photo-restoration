# Data Lifecycle Service

Owns what happens to a result file after a job completes: archiving free-tier results
to cold storage, and restoring them on request or subscription upgrade.

## Responsibilities

- Archive a free user's result file to Glacier after the retention window, and remove it from S3
- On upgrade or explicit request, thaw an archived result (Expedited retrieval first,
  falling back to Standard if capacity is unavailable)
- Restore a thawed object back to S3 once Glacier retrieval completes, and clean up the archive

## Layout

- `domain/` — `ArchivedResult` aggregate (archived / thawing / restored states), value objects,
  `ArchiveRepository` port
- `application/` — `ArchiveFreeUserResult`, `InitiateThaw`, `RestoreFromGlacier` use cases
- `infrastructure/` — DynamoDB repository, S3 Glacier-class cold storage, S3 file storage
- `presentation/archive_webhook/` — webhook triggered by archive-eligible job events
- `presentation/thaw_webhook/` — webhook triggered by subscription-upgrade events
- `presentation/restore_lambda/` — Lambda handler triggered by Glacier retrieval completion

## Collaborates with

- **Billing** — a `SubscriptionActivated` event triggers a thaw of the user's archived results
- **Restoration** — reacts to job-completed events to know when a result becomes archive-eligible
