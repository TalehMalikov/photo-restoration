# app.py
#
# Webhook entrypoint triggered by completed-job notifications
#
# Author: Taleh Malikov
##

import json

from fastapi import Depends, FastAPI

from common.aws_clients import ses_client
from common.config import get_env
from common.logging import get_logger
from common.sns_messages import read_sns_message
from common.sns_subscriptions import confirm_if_subscription_confirmation
from services.notification.application.send_job_completion_email import SendJobCompletionEmail
from services.notification.domain.notification_request import NotificationRequest
from services.notification.infrastructure.identity_profile_lookup import IdentityProfileLookup
from services.notification.infrastructure.ses_email_sender import SesEmailSender
from shared_kernel.job_id import JobId
from shared_kernel.user_id import UserId

logger = get_logger(__name__)
app = FastAPI(title="Notification Webhook")


def _build_use_case():
    """
    :return: a SendJobCompletionEmail use case wired up from environment config

    Now that Identity exists, profile_lookup calls its API (IdentityProfileLookup)
    instead of reading the accounts table directly (RdsProfileLookup, now unused).
    """
    region = get_env("AWS_REGION_NAME", default="us-east-1")
    return SendJobCompletionEmail(
        email_sender=SesEmailSender(ses_client(region)),
        profile_lookup=IdentityProfileLookup(get_env("IDENTITY_SERVICE_URL", required=True)),
        sender_address=get_env("MAIL_DEFAULT_SENDER", required=True),
        job_details_url_base=get_env("JOB_DETAILS_URL_BASE", required=True),
    )


@app.get("/")
def home():
    """Health check endpoint."""
    return {"message": "Notification webhook - POST notifications to /send-email-request"}


@app.post("/send-email-request")
def send_email_request(body=Depends(read_sns_message)):
    """
    Handles an SNS notification announcing a completed job, and emails
    the job's owner a link to their results.
    :param body: verified SNS message (injected)
    :return: a status response
    """
    if confirm_if_subscription_confirmation(body):
        return {"message": "subscription confirmed"}

    if body.get("Type") != "Notification":
        return {"message": "ignored"}

    data = json.loads(body["Message"])
    notification_request = NotificationRequest(
        job_id=JobId.from_string(data["job_id"]),
        user_id=UserId.from_string(data["user_id"]),
        complete_time=data["complete_time"],
    )

    use_case = _build_use_case()
    error = use_case.execute(notification_request)
    if error:
        logger.error(error)
        return {"message": f"error: {error}"}

    return {"message": "email sent"}

### EOF
