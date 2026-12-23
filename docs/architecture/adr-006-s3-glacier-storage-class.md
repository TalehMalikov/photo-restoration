# ADR-006: S3 Glacier storage class instead of Glacier vaults

**Status:** Accepted - replaces the storage API assumed by ADR-004, not its reasoning

## Context

The archive originally used Amazon Glacier's own vault API. AWS no longer accepts new
customers for that service and recommends the S3 Glacier storage classes instead, so a
fresh AWS account could not run this system at all.

## Decision

Keep archives in a separate S3 bucket, written in the `GLACIER` (Flexible Retrieval)
storage class. The flow doesn't change: archive, delete the original, retrieve on upgrade
(Expedited, then Standard), copy back, delete the archive.

- Each archive's key is its job ID. S3's "retrieval completed" event carries only the key,
  and that is enough for the restore Lambda to know which job it belongs to.
- S3 publishes that event to the same SNS topic the vault used to.

## Alternatives considered

**Change the storage class of the result file in place.** Fewer moving parts, but retrieval
only makes a temporary readable copy; making it permanent again still needs a copy step.
Keeping a separate bucket also leaves the ordering guarantees in ADR-005 as they were.

**Glacier Instant Retrieval.** Readable in milliseconds, so there would be nothing to
withhold from free users and no thaw flow. Storage also costs more.

## Consequences

Flexible Retrieval bills at least 90 days of storage per archive, even if it is restored
sooner. The 3-minute default window suits a demo; a real deployment should raise
`archive_delay_seconds`.
