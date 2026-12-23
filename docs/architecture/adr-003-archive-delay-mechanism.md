# ADR-003: Archive delay mechanism (EventBridge Scheduler)

**Status:** Accepted - carried forward from the original project unchanged

This decision was made during the earlier coursework version and is deliberately kept as-is in
this rewrite - only the surrounding code structure changed (DDD/Clean Architecture, FastAPI,
ECS Fargate instead of EC2), not this reasoning.

## Context

Once a free-tier job completes, its result file should stay immediately downloadable for a
short retention window before Data Lifecycle archives it to Glacier. That needs a delay
between "job completed" and "check the user's current role and archive if they're still
free" - and it needs to not hold any compute resource for the whole delay, since that delay
could be minutes or days depending on the retention policy.

## Decision

**EventBridge Scheduler**: create a one-time, per-job schedule the moment a job completes,
targeting the archive-eligible flow. No workflow engine, no held state, no central
coordinator - it fits the choreography style the rest of the system already uses.

## Alternatives considered

**1. Lambda with a `sleep()`.**
Rejected - Lambda's max execution time is 15 minutes, so it can't cover longer delays at
all, and even under that limit, paying for a Lambda to sit idle in a sleep call is neither
scalable nor cost-effective for a delay measured in minutes to days.

**2. SQS delay queues / abusing visibility timeout as a fake delay.**
Rejected - SQS's native delivery delay is capped at 15 minutes. Extending a message's
visibility timeout to fake a longer delay is an anti-pattern, and it doesn't scale: SQS has
a hard cap on in-flight messages, which a free tier with a large user base would eventually
hit if every pending archive were sitting in-flight in a queue.

**3. Step Functions.**
Seriously considered - Step Functions has a built-in wait state and doesn't hold compute
while waiting, so it satisfies the resource-cost concern. Rejected anyway because Step
Functions is fundamentally an *orchestration* tool: it holds state about where a workflow
is and centrally manages its transitions. The rest of this system deliberately uses
choreography (services reacting to events, no central coordinator), and reaching for an
orchestrator for a single delay step would introduce a stateful, centrally-coordinated
component into an otherwise stateless system for no real benefit. Orchestration earns its
keep once there's something that genuinely needs rollback/compensation across multiple
steps - a future payment flow, for instance - and the archive delay isn't that.

**4. EventBridge Scheduler (chosen).**
Purpose-built for "run this once at a specific time," with no workflow state and no
coordinator - which matches choreography exactly. The service that completes a job creates
a one-off schedule and moves on; the schedule fires the archive-eligible event on its own,
later, with nothing held in the meantime.

## Consequences

`infra/scheduler.tf` provisions the EventBridge Scheduler group and the IAM permissions the
Restoration worker needs to create schedules in it. The worker's `_run_job()` calls this via
the `ArchiveScheduler` port (`services/restoration/application/ports.py`), implemented by
`EventBridgeArchiveScheduler` (`services/restoration/infrastructure/eventbridge_archive_scheduler.py`),
right after a job is marked COMPLETED: it creates a one-time, self-deleting
(`ActionAfterCompletion: DELETE`) schedule targeting the `archive_eligible` SNS topic, with
the job/user/S3 details baked into the schedule's static input payload. The worker doesn't
know or care whether the user is free or premium - Data Lifecycle's archive webhook makes
that call when the schedule actually fires, which is exactly the choreography split this ADR
argues for. Scheduling failures are logged and swallowed rather than failing the job, on the
same best-effort reasoning as ADR-005.
