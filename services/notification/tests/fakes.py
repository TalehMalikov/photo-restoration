# fakes.py
#
# In-memory fakes for Notification's outbound ports, used by unit tests
#
# Author: Taleh Malikov
##


class FakeEmailSender:
    """In-memory stand-in for EmailSender. Records everything sent."""

    def __init__(self):
        self.sent = []

    def send(self, recipient, sender, subject, body):
        self.sent.append({"recipient": recipient, "sender": sender, "subject": subject, "body": body})
        return None


class FakeProfileLookup:
    """In-memory stand-in for ProfileLookup. Pre-load `emails[user_id_value]` before use."""

    def __init__(self):
        self.emails = {}

    def get_email(self, user_id):
        email = self.emails.get(user_id.value)
        if email is None:
            return f"no profile found for user {user_id.value}", None
        return None, email

### EOF
