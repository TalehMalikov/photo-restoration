# user_profile.py
#
# UserProfile entity: role, institution, and identity attributes
#
# Author: Taleh Malikov
##

from dataclasses import dataclass
from enum import Enum

from shared_kernel.user_id import UserId


class UserRole(str, Enum):
    """
    A user's subscription tier. Redeclared here rather than imported from
    Restoration/Billing - each bounded context owns its own copy of this
    concept instead of depending on another service's domain types.
    """

    FREE = "free_user"
    PREMIUM = "premium_user"


@dataclass
class UserProfile:
    """A registered user's profile: identity, contact info, and subscription tier."""

    identity_id: UserId
    name: str
    email: str
    institution: str
    role: UserRole

    @staticmethod
    def register(identity_id, name, email, institution):
        """
        Creates a new profile for a first-time Globus Auth login. New users
        always start out as free-tier.
        :param identity_id: Globus Auth identity, wrapped as a UserId
        :param name: user's display name
        :param email: user's email address
        :param institution: user's affiliated institution
        :return: a new UserProfile with role FREE
        """
        return UserProfile(identity_id=identity_id, name=name, email=email, institution=institution, role=UserRole.FREE)

    def upgrade_to_premium(self):
        """Marks the profile as premium. Idempotent - upgrading twice is harmless."""
        self.role = UserRole.PREMIUM

    def is_premium(self):
        """
        :return: True if this user currently has premium access
        """
        return self.role == UserRole.PREMIUM

### EOF
