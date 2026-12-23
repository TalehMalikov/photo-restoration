# test_get_user_profile.py
#
# Unit tests for GetUserProfile
#
# Author: Taleh Malikov
##

from shared_kernel.user_id import UserId
from services.identity.application.get_user_profile import GetUserProfile
from services.identity.domain.user_profile import UserProfile
from services.identity.tests.fakes import FakeUserRepository


def test_returns_profile_when_found():
    """An existing user's profile is returned as-is."""
    repo = FakeUserRepository()
    profile = UserProfile.register(
        identity_id=UserId.from_string("user-1"), name="Taleh", email="taleh@example.com", institution="Example University"
    )
    repo.save(profile)

    use_case = GetUserProfile(user_repository=repo)
    error, result = use_case.execute(UserId.from_string("user-1"))

    assert error is None
    assert result.name == "Taleh"


def test_returns_error_when_not_found():
    """A missing user fails cleanly rather than returning None silently."""
    use_case = GetUserProfile(user_repository=FakeUserRepository())
    error, result = use_case.execute(UserId.from_string("user-1"))
    assert error is not None
    assert result is None

### EOF
