# ADR-001: DDD + Clean Architecture over a simpler layered/MVC approach

**Status:** Accepted

## Context

This project started as a university course assignment: a single Flask app plus a
handful of small standalone Flask/Lambda utility scripts (notify, archive, thaw, restore),
each built assignment-by-assignment. Business logic lived directly in route handlers and
helper functions, mixed in with AWS SDK calls - it worked for grading, but it doesn't
demonstrate intentional software architecture, and it's hard to test a route handler that
also talks to S3 and DynamoDB inline.

Rewriting from scratch (see the project README for why this is a clean-room rewrite, not a
refactor of the original) is a chance to structure the same product idea and AWS logic
properly, in a way I can actually explain and defend decision-by-decision in an interview.

## Decision

Apply Domain-Driven Design (explicit bounded contexts, aggregates that enforce their own
invariants, a ubiquitous language) together with Clean Architecture layering
(domain -> application -> infrastructure -> presentation) within each bounded context, in a
monorepo with a thin shared kernel for the few identifiers/errors that genuinely cross
service boundaries (`JobId`, `UserId`).

## Alternatives considered

**1. Keep the original Flask-app-per-utility structure, just clean up style.**
Rejected - doesn't demonstrate architectural intent. It would still just be the assignment,
with nicer variable names.

**2. Layered architecture without DDD** (controllers/services/models, no explicit bounded
contexts or aggregates).
Rejected - doesn't force explicit boundaries between concerns like Identity vs. Billing vs.
Data Lifecycle. Being able to explain *why* something is its own service (see ADR-002) is
exactly what I want out of this rewrite, and a generic layered structure doesn't require
making that decision at all.

**3. Full microservices, each in its own repo.**
Rejected, for now - that's real operational overhead (separate CI, separate versioning,
separate deploy pipelines) for a solo portfolio project without a team behind it. A monorepo
with a shared kernel and strict internal boundaries gets the same architectural benefits
without the repo-management cost, and nothing about the current structure would need a
rewrite to split services into separate repos later - each one is already self-contained
under `services/<name>/`.

**4. Ports-and-adapters without DDD's tactical patterns** (no aggregates/value objects, just
interfaces and implementations).
Considered, but it doesn't fully hold together on its own: once you have ports, the actual
behavioral logic (what state transitions are valid for a `Job`, what invariants an
`ArchivedResult` must maintain) needs somewhere to live that isn't a route handler or a
repository implementation. That's exactly what DDD's aggregates are for, so the two ended up
combined rather than picking one over the other.

## Consequences

Unit tests exercise domain and application code entirely through in-memory fakes (not
mocks) - the full test suite runs with no AWS credentials, no network calls, and no real
infrastructure. The cost is more ceremony than the original single Flask app had: every use
case is its own class with an explicit constructor and `execute()` method, which is more
files and more indirection than strictly necessary to solve the underlying problem. That
ceremony is the point of this rewrite, though - it's meant to demonstrate the architecture,
not just re-solve the assignment in fewer lines.
