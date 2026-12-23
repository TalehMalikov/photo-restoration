# get_user_profile.py
#
# GetUserProfile use case
#
# Author: Taleh Malikov
##


class GetUserProfile:
    """Fetches a user's profile - the read path other services depend on."""

    def __init__(self, user_repository):
        """
        :param user_repository: port used to fetch the profile
        """
        self.user_repository = user_repository

    def execute(self, identity_id):
        """
        :param identity_id: ID of the user to fetch
        :return: (error message, None) on failure (including not found), or (None, UserProfile) on success
        """
        error, profile = self.user_repository.get_by_id(identity_id)
        if error:
            return error, None
        if profile is None:
            return f"no profile found for user {identity_id.value}", None
        return None, profile

### EOF
