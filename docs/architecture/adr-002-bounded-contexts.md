# ADR-002: Bounded context boundaries

**Status:** Accepted

## Context

The original assignment's components were really deployment units (a web app, a notify
script, an archive Flask app, a thaw Flask app, a restore Lambda) rather than named domain
concepts - the directory layout followed *what runs where*, not *what owns what*. Rewriting
from scratch means actually naming the bounded contexts instead of inheriting that shape.

## Decision

Five bounded contexts: **Restoration**, **Data Lifecycle**, **Notification**, **Identity**,
**Billing**. Each owns exactly one aggregate's writes and talks to the others only over
their public API or through SNS/SQS events - never by reaching into another service's
database.

## Alternatives considered

**Merging Identity + Billing into one "Account" context.**
I proposed this myself early on, and it was the wrong call. Authentication/authorization
(who is this user, what's their role) and payment processing (talking to Stripe, tracking
subscription state) are different reasons to change - a Stripe API version bump has nothing
to do with how Globus OAuth works, and vice versa. It also breaks cleanly on the event flow:
Billing publishes `SubscriptionActivated`, and Identity is just *one* of its consumers (Data
Lifecycle's thaw process is another). Merging them would turn Identity into something that
both reacts to Billing's events and, if merged, would need an artificial internal call to
itself.

**Splitting Data Lifecycle further** (separate Archive and Restore contexts).
Rejected - archiving and restoring both operate on the same aggregate (`ArchivedResult`) and
answer the same underlying policy question: should this free user's data currently be in
cold storage or not. Splitting them would mean two different services owning writes to the
same conceptual entity, which defeats the point of a bounded context owning its own data.

**Folding Notification into Restoration** (since today it only reacts to job completions).
Rejected - keeping it separate means Notification's responsibility doesn't grow every time
Restoration's `Job` model changes, and leaves room for Notification to react to Data
Lifecycle's or Billing's events later (e.g. "your file has been restored," "your
subscription is active") without Restoration ever needing to know email exists.

## Consequences

Every service owns exactly one aggregate's writes: `Job` (Restoration), `ArchivedResult`
(Data Lifecycle), `UserProfile` (Identity), `Subscription` (Billing). Notification
deliberately persists nothing - it's stateless by design, just a reaction to an event.
Cross-context reads go over a real API call (e.g. Identity's
`GET /identity/profile/{id}`, which Restoration, Data Lifecycle, and Notification all call)
rather than a shared database table, at the cost of an extra network hop and having to
decide what to do when that call fails - see ADR-005 for how that fail-safe direction is
actually chosen per case.
