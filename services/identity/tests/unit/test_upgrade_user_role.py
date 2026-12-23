# test_upgrade_user_role.py
#
# Unit tests for UpgradeUserRole
#
# Author: Taleh Malikov
##

from shared_kernel.user_id import UserId
from services.identity.application.upgrade_user_role import UpgradeUserRole
from services.identity.domain.user_profile import UserProfile, UserRole
from services.identity.tests.fakes import FakeUserRepository


def test_upgrades_existing_user_to_premium():
    """An existing free user is upgraded to premium and the change is persisted."""
    repo = FakeUserRepository()
    profile = UserProfile.register(
        identity_id=UserId.from_string("user-1"), name="Taleh", email="taleh@example.com", institution="Example University"
    )
    repo.save(profile)

    use_case = UpgradeUserRole(user_repository=repo)
    error = use_case.execute(UserId.from_string("user-1"))

    assert error is None
    assert repo.profiles["user-1"].role == UserRole.PREMIUM


def test_returns_error_when_user_not_found():
    """Upgrading a nonexistent user fails cleanly."""
    use_case = UpgradeUserRole(user_repository=FakeUserRepository())
    error = use_case.execute(UserId.from_string("user-1"))
    assert error is not None

### EOF
