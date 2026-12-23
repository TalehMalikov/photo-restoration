# user_repository.py
#
# UserRepository interface (port)
#
# Author: Taleh Malikov
##

from abc import ABC, abstractmethod


class UserRepository(ABC):
    """Persistence contract for UserProfile entities, implemented in infrastructure/."""

    @abstractmethod
    def save(self, profile):
        """
        :param profile: the UserProfile to save (insert or full overwrite)
        :return: error message on failure, or None on success
        """
        ...

    @abstractmethod
    def get_by_id(self, identity_id):
        """
        :param identity_id: ID of the user to fetch
        :return: (error message, None) on failure, or (None, UserProfile or None) on success
        """
        ...

### EOF
