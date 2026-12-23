# ports.py
#
# Outbound ports: IdentityProvider (Globus)
#
# Author: Taleh Malikov
##

from abc import ABC, abstractmethod


class IdentityProvider(ABC):
    """Verifies a Globus Auth callback and returns the authenticated identity's attributes."""

    @abstractmethod
    def resolve_identity(self, auth_code):
        """
        Exchanges a Globus Auth authorization code for the caller's identity attributes.
        :param auth_code: authorization code returned by Globus Auth's login redirect
        :return: error message on failure, or a dict with identity_id/name/email/institution on success
        """
        ...

### EOF
