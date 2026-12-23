# test_value_objects.py
#
# Unit tests for JobSizePolicy
#
# Author: Taleh Malikov
##

import pytest

from services.restoration.domain.value_objects import JobSizePolicy, JobTooLargeError, UserRole


def test_ensure_allowed_passes_for_free_user_under_limit():
    """A free user's job under the size limit is allowed."""
    policy = JobSizePolicy(free_tier_max_bytes=1000)
    policy.ensure_allowed(size_bytes=500, role=UserRole.FREE)


def test_ensure_allowed_raises_for_free_user_over_limit():
    """A free user's job over the size limit is rejected."""
    policy = JobSizePolicy(free_tier_max_bytes=1000)
    with pytest.raises(JobTooLargeError):
        policy.ensure_allowed(size_bytes=5000, role=UserRole.FREE)


def test_ensure_allowed_passes_for_premium_user_over_limit():
    """A premium user can submit a job of any size."""
    policy = JobSizePolicy(free_tier_max_bytes=1000)
    policy.ensure_allowed(size_bytes=999999, role=UserRole.PREMIUM)

### EOF
