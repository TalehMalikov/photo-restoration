# Shared Kernel

Genuinely universal domain concepts referenced across more than one bounded context —
currently just identifier value objects (`JobId`, `UserId`) and common domain-level
error types.

Deliberately kept thin. If this package starts accumulating business logic or grows
past a handful of files, that's a signal two services are too tightly coupled and
should either be merged or given their own separate definitions instead of sharing one.
