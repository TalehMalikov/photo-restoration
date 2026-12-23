# test_user_profile.py
#
# Unit tests for the UserProfile entity
#
# Author: Taleh Malikov
##

from shared_kernel.user_id import UserId
from services.identity.domain.user_profile import UserProfile, UserRole


def test_register_creates_free_profile():
    """A newly registered profile always starts out free-tier."""
    profile = UserProfile.register(
        identity_id=UserId.from_string("user-1"), name="Taleh", email="taleh@example.com", institution="Example University"
    )
    assert profile.role == UserRole.FREE
    assert profile.is_premium() is False


def test_upgrade_to_premium_sets_role():
    """upgrade_to_premium() moves the profile's role to PREMIUM."""
    profile = UserProfile.register(
        identity_id=UserId.from_string("user-1"), name="Taleh", email="taleh@example.com", institution="Example University"
    )
    profile.upgrade_to_premium()
    assert profile.role == UserRole.PREMIUM
    assert profile.is_premium() is True


def test_upgrade_to_premium_is_idempotent():
    """Upgrading an already-premium profile doesn't error or change anything unexpectedly."""
    profile = UserProfile.register(
        identity_id=UserId.from_string("user-1"), name="Taleh", email="taleh@example.com", institution="Example University"
    )
    profile.upgrade_to_premium()
    profile.upgrade_to_premium()
    assert profile.role == UserRole.PREMIUM

### EOF
