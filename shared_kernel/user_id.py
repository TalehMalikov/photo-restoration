# user_id.py
#
# UserId value object shared across service boundaries
#
# Author: Taleh Malikov
##

from dataclasses import dataclass


@dataclass(frozen=True)
class UserId:
    """Wraps a user's Globus Auth identity UUID so it can't be mixed up with a plain string."""

    value: str

    @staticmethod
    def from_string(value):
        """
        :param value: raw Globus Auth identity UUID
        :return: a UserId wrapping the given value
        """
        if not value:
            raise ValueError("user id cannot be empty")
        return UserId(value=value)

    def __str__(self):
        return self.value

### EOF
