# test_authenticate_user.py
#
# Unit tests for AuthenticateUser
#
# Author: Taleh Malikov
##

from services.identity.application.authenticate_user import AuthenticateUser
from services.identity.domain.user_profile import UserRole
from services.identity.tests.fakes import FakeIdentityProvider, FakeUserRepository


def test_registers_new_user_on_first_login():
    """A first-time login creates a new free-tier profile."""
    identity_provider = FakeIdentityProvider()
    identity_provider.identities["auth-code-1"] = {
        "identity_id": "user-1",
        "name": "Taleh",
        "email": "taleh@example.com",
        "institution": "Example University",
    }
    user_repository = FakeUserRepository()

    use_case = AuthenticateUser(identity_provider=identity_provider, user_repository=user_repository)
    error, profile = use_case.execute("auth-code-1")

    assert error is None
    assert profile.role == UserRole.FREE
    assert "user-1" in user_repository.profiles


def test_loads_existing_profile_without_overwriting_it():
    """A returning user's existing profile (and role) is loaded, not reset."""
    identity_provider = FakeIdentityProvider()
    identity_provider.identities["auth-code-1"] = {
        "identity_id": "user-1",
        "name": "Taleh",
        "email": "taleh@example.com",
        "institution": "Example University",
    }
    user_repository = FakeUserRepository()

    use_case = AuthenticateUser(identity_provider=identity_provider, user_repository=user_repository)
    _, first_profile = use_case.execute("auth-code-1")
    first_profile.upgrade_to_premium()
    user_repository.save(first_profile)

    error, second_profile = use_case.execute("auth-code-1")

    assert error is None
    assert second_profile.role == UserRole.PREMIUM


def test_returns_error_for_invalid_auth_code():
    """An unrecognized auth code fails cleanly."""
    use_case = AuthenticateUser(identity_provider=FakeIdentityProvider(), user_repository=FakeUserRepository())
    error, profile = use_case.execute("bad-code")
    assert error is not None
    assert profile is None

### EOF
