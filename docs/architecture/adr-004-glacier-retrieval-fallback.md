# ADR-004: Expedited-vs-Standard Glacier retrieval fallback

**Status:** Accepted - carried forward from the original project unchanged

## Context

When a Premium upgrade needs to pull a user's archived files back from Glacier, retrieval
isn't instant, and Glacier offers different speed/cost tiers for it. Expedited retrieval
typically finishes in minutes; Standard takes hours. AWS doesn't guarantee Expedited
capacity is available - it can reject a request with an insufficient-capacity error under
high regional demand.

## Decision

Try Expedited retrieval first. If Glacier can't serve it, fall back to Standard
automatically, rather than surfacing the capacity error to the user.

## Alternatives considered

**1. Always use Standard.**
Simplest and most reliable, but throws away a materially better user experience (minutes vs.
hours) on every retrieval, even when Expedited capacity happens to be available. Rejected as
leaving a free win on the table.

**2. Always attempt Expedited, surface a failure if it's rejected, let the user/an operator
retry manually.**
Rejected - turns a transient AWS capacity blip into a user-visible failure and a manual
retry burden, when a fully automatic fallback costs almost nothing extra to implement.

**3. Bulk retrieval tier.**
Rejected - Bulk is Glacier's cheapest and slowest tier (historically up to 5-12 hours),
meant for retrieving large batches of archives at once. It doesn't fit restoring a single
result file for one user who just upgraded and is actively waiting on it.

## Consequences

`InitiateThaw._thaw_one` (`services/data_lifecycle/application/initiate_thaw.py`) tries
Expedited, catches a failure, retries Standard, and only returns an error if both tiers
fail. The tier actually used is recorded on the `ArchivedResult` via the `RetrievalTier`
value object, so it's always visible after the fact which path a given restore took. This is
a best-effort optimization, not a guarantee - a user can still end up on Standard if
Expedited capacity simply isn't available at that moment.

Separately, when thawing a whole batch of a user's archived results at once,
`InitiateThaw.execute` skips individual failures rather than aborting the batch - one
problematic archive shouldn't block the rest of that user's files from thawing.
