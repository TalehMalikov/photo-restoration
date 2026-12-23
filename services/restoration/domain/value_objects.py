# value_objects.py
#
# JobStatus, InputFile, and related value objects for the Restoration domain
#
# Author: Taleh Malikov
##

from dataclasses import dataclass
from enum import Enum

from shared_kernel.errors import DomainError


class JobStatus(str, Enum):
    """Lifecycle states of a restoration job."""

    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class UserRole(str, Enum):
    """User subscription tier, as known to the Restoration service."""

    FREE = "free_user"
    PREMIUM = "premium_user"


@dataclass(frozen=True)
class InputFile:
    """Metadata for an uploaded input file."""

    file_name: str
    size_bytes: int
    s3_bucket: str
    s3_key: str


class JobTooLargeError(DomainError):
    """Raised when a free-tier user submits a job over the size limit."""


class JobSizePolicy:
    """
    Enforces the free-tier job size limit. Lives here rather than as a Job
    method since the check needs the submitting user's role, which the
    Job aggregate itself doesn't know about.
    """

    def __init__(self, free_tier_max_bytes):
        """
        :param free_tier_max_bytes: max input file size allowed for free users
        """
        self.free_tier_max_bytes = free_tier_max_bytes

    def ensure_allowed(self, size_bytes, role):
        """
        Checks whether a submission of this size is allowed for this role.
        :param size_bytes: size of the input file
        :param role: role of the submitting user
        :raises JobTooLargeError: if a free user exceeds the limit
        """
        if role == UserRole.FREE and size_bytes > self.free_tier_max_bytes:
            raise JobTooLargeError(
                f"file size {size_bytes} bytes exceeds free tier limit of {self.free_tier_max_bytes} bytes"
            )

### EOF
