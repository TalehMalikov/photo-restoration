# ses_email_sender.py
#
# EmailSender implementation backed by SES
#
# Author: Taleh Malikov
##

from botocore.exceptions import ClientError

from services.notification.application.ports import EmailSender


class SesEmailSender(EmailSender):
    """EmailSender implementation backed by SES."""

    def __init__(self, ses_client):
        """
        :param ses_client: boto3 SES client
        """
        self.ses = ses_client

    def send(self, recipient, sender, subject, body):
        """
        :param recipient: recipient email address
        :param sender: sender email address
        :param subject: email subject line
        :param body: plain-text email body
        :return: error message on failure, or None on success
        """
        try:
            self.ses.send_email(
                Source=sender,
                Destination={"ToAddresses": [recipient]},
                Message={"Subject": {"Data": subject}, "Body": {"Text": {"Data": body}}},
            )
            return None
        except ClientError as e:
            return f"ses send error: {str(e)}"

### EOF
