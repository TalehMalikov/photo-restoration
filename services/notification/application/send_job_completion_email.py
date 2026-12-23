# send_job_completion_email.py
#
# SendJobCompletionEmail use case
#
# Author: Taleh Malikov
##


class SendJobCompletionEmail:
    """Notifies a user by email that their restoration job has finished."""

    def __init__(self, email_sender, profile_lookup, sender_address, job_details_url_base):
        """
        :param email_sender: port used to send the email
        :param profile_lookup: port used to look up the recipient's email address
        :param sender_address: "from" address for outgoing emails
        :param job_details_url_base: URL prefix; the job ID is appended to build the link
        """
        self.email_sender = email_sender
        self.profile_lookup = profile_lookup
        self.sender_address = sender_address
        self.job_details_url_base = job_details_url_base

    def execute(self, notification_request):
        """
        :param notification_request: a NotificationRequest describing the completed job
        :return: error message on failure, or None on success
        """
        error, recipient = self.profile_lookup.get_email(notification_request.user_id)
        if error:
            return error

        subject = f"Results available for job {notification_request.job_id.value}"
        body = (
            f"Your restoration job completed at {notification_request.complete_time}. "
            f"Click here to view job details and results:\n"
            f"{self.job_details_url_base}{notification_request.job_id.value}"
        )

        return self.email_sender.send(recipient=recipient, sender=self.sender_address, subject=subject, body=body)

### EOF
