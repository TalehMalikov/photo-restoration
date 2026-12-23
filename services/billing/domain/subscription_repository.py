# subscription_repository.py
#
# SubscriptionRepository interface (port)
#
# Author: Taleh Malikov
##

from abc import ABC, abstractmethod


class SubscriptionRepository(ABC):
    """Persistence contract for Subscription entities, implemented in infrastructure/."""

    @abstractmethod
    def save(self, subscription):
        """
        :param subscription: the Subscription to save
        :return: error message on failure, or None on success
        """
        ...

    @abstractmethod
    def get_by_user_id(self, user_id):
        """
        :param user_id: ID of the user whose subscription to fetch
        :return: (error message, None) on failure, or (None, Subscription or None) on success
        """
        ...

### EOF
