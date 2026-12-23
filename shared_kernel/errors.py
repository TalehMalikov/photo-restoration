# errors.py
#
# Common domain-level exceptions shared across services
#
# Author: Taleh Malikov
##


class DomainError(Exception):
    """Base class for domain-level errors."""


class NotFoundError(DomainError):
    """Raised when a requested item doesn't exist."""


class NotAuthorizedError(DomainError):
    """Raised when the requesting user isn't allowed to do this."""


class ConcurrencyError(DomainError):
    """Raised when a repository update's expected state no longer matches storage."""

### EOF
