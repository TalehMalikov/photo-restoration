# ADR-005: Consistency and failure-mode handling (SAGA considerations)

**Status:** Accepted - core reasoning carried forward from the original project, fail-safe
direction reasoning added during this rewrite

## Context

None of Restoration's or Data Lifecycle's multi-step flows use distributed transactions -
every step against S3, DynamoDB, or Glacier is its own independent call with its own
success/failure. A flow like "archive: read from S3 -> write to Glacier -> save the archive
record -> delete from S3" or "restore: read from Glacier -> write to S3 -> delete from
Glacier -> delete the archive record" therefore has a real, if narrow, window where a later
step fails after an earlier one already succeeded.

## Decision

Don't implement SAGA-style compensating transactions or rollback for these flows. Instead,
deliberately order each flow's steps so that whichever one fails, the failure mode is
harmless or recoverable - never silently-lost data. This carries forward the original
project's reasoning essentially unchanged: S3, DynamoDB, and Glacier are all extremely
durable AWS-managed services, and the odds of a mid-sequence failure are low enough that
compensating-transaction logic isn't worth the added complexity at this scale. The
mitigation lives in step ordering, not rollback.

## Where this shows up in the code

**`ArchiveFreeUserResult`** (`services/data_lifecycle/application/archive_free_user_result.py`):
read from S3 -> archive to Glacier -> save the `ArchivedResult` record -> delete from S3, in
that order. If the final delete fails, the file just exists in both S3 and Glacier for a
while - wasteful, not lossy. Deleting from S3 *before* confirming the Glacier archive and the
DynamoDB record both succeeded would risk losing the file outright if either of those failed
first.

**`RestoreFromGlacier`** (`services/data_lifecycle/application/restore_from_glacier.py`):
fetch the retrieved bytes -> write to S3 -> delete the Glacier archive -> delete the archive
record, in that order. If a later step fails, worst case the file briefly exists in two
places, or the archive record lingers longer than it should - never a lost file.

**`InitiateThaw`** processes each of a user's archived results independently and skips
per-item failures rather than aborting the whole batch (see ADR-004) - one bad archive
shouldn't block the rest.

**`RestorationWorker`** (`services/restoration/presentation/worker/restoration_worker.py`):
deletes a job's message only once the outcome is saved. If a worker dies partway, SQS
delivers the message again and the next worker resumes the job; on the third attempt it is
marked `FAILED`, so no job stays `RUNNING` forever. Redelivery is proof that the first
worker died because the restorer's time limit is shorter than the visibility timeout.

**Fail-safe direction on cross-service lookup failures** is chosen by the actual cost of
being wrong, not a blanket default - the same *shape* of problem (a dependency call can fail)
gets opposite answers depending on what each mistake actually costs:

- Restoration's `get_current_user_role` (`services/restoration/presentation/api/routes.py`)
  defaults to `FREE` if the Identity lookup fails. Wrongly treating a Premium user as Free
  for one request just means an overly conservative size-limit check - low-cost, and
  recoverable on the next request.
- Data Lifecycle's archive webhook's `_is_user_still_free`
  (`services/data_lifecycle/presentation/archive_webhook/app.py`) does the *opposite* -
  it defaults to treating the user as Premium (skip archiving) if the same kind of lookup
  fails. Wrongly archiving a Premium user's data breaks an actual product guarantee
  ("Premium users always have all their data available for download"); wrongly skipping a
  Free user's archive just delays cleanup a bit. Same failure, opposite direction, because
  the two mistakes aren't equally costly.

**Billing's `CreateSubscription`** treats publishing the `SubscriptionActivated` event as
best-effort: a publish failure doesn't fail the use case. By the time that event would be
published, the Stripe subscription is already real and the user has already been charged -
rolling back a successful charge because an internal SNS publish failed would be a worse
outcome for the user than a delayed premium-role upgrade that can be resolved separately.

## Consequences

No compensating-transaction or rollback code exists anywhere in this codebase, by design -
every multi-step flow's safety comes entirely from the order its steps run in, documented
inline at each call site as well as here. This trades perfect consistency for simplicity, on
the explicit bet that S3/DynamoDB/Glacier/SNS failures are rare enough, and the resulting
failure windows narrow enough, that the small residual risk (wasted storage, a stale flag, a
delayed email) is cheaper than building and maintaining real SAGA compensation. If this were
a payments-critical flow instead of a photo file lifecycle, that tradeoff would likely
flip - which is the same distinction ADR-003 draws between choreography and orchestration.
