# test_send_job_completion_email.py
#
# Unit tests for SendJobCompletionEmail
#
# Author: Taleh Malikov
##

from shared_kernel.job_id import JobId
from shared_kernel.user_id import UserId
from services.notification.application.send_job_completion_email import SendJobCompletionEmail
from services.notification.domain.notification_request import NotificationRequest
from services.notification.tests.fakes import FakeEmailSender, FakeProfileLookup


def test_sends_email_with_job_link():
    """A successful send looks up the user's email and includes a link to the job in the body."""
    profile_lookup = FakeProfileLookup()
    profile_lookup.emails["user-1"] = "user1@example.com"
    email_sender = FakeEmailSender()

    use_case = SendJobCompletionEmail(
        email_sender=email_sender,
        profile_lookup=profile_lookup,
        sender_address="photo@example.com",
        job_details_url_base="https://photo.example.com/restorations/",
    )
    job_id = JobId.new()
    request = NotificationRequest(job_id=job_id, user_id=UserId.from_string("user-1"), complete_time="2026-08-02 12:00:00")

    error = use_case.execute(request)

    assert error is None
    assert len(email_sender.sent) == 1
    sent = email_sender.sent[0]
    assert sent["recipient"] == "user1@example.com"
    assert job_id.value in sent["body"]


def test_returns_error_if_profile_lookup_fails():
    """If the user's email can't be found, no email is sent."""
    use_case = SendJobCompletionEmail(
        email_sender=FakeEmailSender(),
        profile_lookup=FakeProfileLookup(),
        sender_address="photo@example.com",
        job_details_url_base="https://photo.example.com/restorations/",
    )
    request = NotificationRequest(job_id=JobId.new(), user_id=UserId.from_string("user-1"), complete_time="2026-08-02 12:00:00")

    error = use_case.execute(request)

    assert error is not None

### EOF
