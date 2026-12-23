# Architecture Decision Records

Design decisions for this project, written as they're made — including alternatives
considered and why they were rejected. Numbered in the order the decisions were made,
not necessarily the order services were built.

- [ADR-001: DDD + Clean Architecture over a simpler layered/MVC approach](adr-001-ddd-clean-architecture.md)
- [ADR-002: Bounded context boundaries](adr-002-bounded-contexts.md)
- [ADR-003: Archive delay mechanism (EventBridge Scheduler)](adr-003-archive-delay-mechanism.md)
- [ADR-004: Expedited-vs-Standard Glacier retrieval fallback](adr-004-glacier-retrieval-fallback.md)
- [ADR-005: Consistency and failure-mode handling (SAGA considerations)](adr-005-consistency-failure-modes.md)
- [ADR-006: S3 Glacier storage class instead of Glacier vaults](adr-006-s3-glacier-storage-class.md)

ADR-003 through ADR-005 carry forward reasoning made during an earlier coursework version
essentially unchanged - the AWS services and the reasoning behind them were kept
deliberately, per the ground rules for this rewrite (see the root README). ADR-001 and
ADR-002 are new to this rewrite itself, and ADR-006 came later.
