# authenticate_user.py
#
# AuthenticateUser use case (Globus Auth callback handling)
#
# Author: Taleh Malikov
##

from shared_kernel.user_id import UserId
from services.identity.domain.user_profile import UserProfile


class AuthenticateUser:
    """
    Handles the Globus Auth callback: resolves the caller's identity, and
    either loads their existing profile or registers a new one on first login.
    """

    def __init__(self, identity_provider, user_repository):
        """
        :param identity_provider: port used to resolve the Globus Auth callback
        :param user_repository: port used to load/save the user's profile
        """
        self.identity_provider = identity_provider
        self.user_repository = user_repository

    def execute(self, auth_code):
        """
        :param auth_code: authorization code returned by Globus Auth's login redirect
        :return: (error message, None) on failure, or (None, UserProfile) on success
        """
        error, identity = self.identity_provider.resolve_identity(auth_code)
        if error:
            return error, None

        identity_id = UserId.from_string(identity["identity_id"])
        error, profile = self.user_repository.get_by_id(identity_id)
        if error:
            return error, None

        if profile is None:
            profile = UserProfile.register(
                identity_id=identity_id,
                name=identity["name"],
                email=identity["email"],
                institution=identity["institution"],
            )
            error = self.user_repository.save(profile)
            if error:
                return error, None

        return None, profile

### EOF
