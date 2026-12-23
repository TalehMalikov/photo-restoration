# upgrade_user_role.py
#
# UpgradeUserRole use case (reacts to SubscriptionActivated events)
#
# Author: Taleh Malikov
##


class UpgradeUserRole:
    """Upgrades a user to premium - triggered by Billing's SubscriptionActivated event."""

    def __init__(self, user_repository):
        """
        :param user_repository: port used to load and save the profile
        """
        self.user_repository = user_repository

    def execute(self, identity_id):
        """
        :param identity_id: ID of the user to upgrade
        :return: error message on failure (including not found), or None on success
        """
        error, profile = self.user_repository.get_by_id(identity_id)
        if error:
            return error
        if profile is None:
            return f"no profile found for user {identity_id.value}"

        profile.upgrade_to_premium()
        return self.user_repository.save(profile)

### EOF
