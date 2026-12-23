# ports.py
#
# Outbound ports: EmailSender, ProfileLookup
#
# Author: Taleh Malikov
##

from abc import ABC, abstractmethod


class EmailSender(ABC):
    """Sends email notifications."""

    @abstractmethod
    def send(self, recipient, sender, subject, body):
        """
        :param recipient: recipient email address
        :param sender: sender email address
        :param subject: email subject line
        :param body: plain-text email body
        :return: error message on failure, or None on success
        """
        ...


class ProfileLookup(ABC):
    """Looks up a user's contact email - a read-only view onto Identity's data."""

    @abstractmethod
    def get_email(self, user_id):
        """
        :param user_id: ID of the user to look up
        :return: error message on failure, or the user's email address on success
        """
        ...

### EOF
