# app.py
#
# Flask/FastAPI webhook entrypoint for archive requests
#
# Author: Taleh Malikov
##

import json

import requests
from fastapi import Depends, FastAPI

from common.aws_clients import dynamodb_resource, s3_client
from common.config import get_env
from common.logging import get_logger
from common.session import service_headers
from common.sns_messages import read_sns_message
from common.sns_subscriptions import confirm_if_subscription_confirmation
from services.data_lifecycle.application.archive_free_user_result import ArchiveFreeUserResult
from services.data_lifecycle.infrastructure.dynamodb_archive_repository import DynamoDbArchiveRepository
from services.data_lifecycle.infrastructure.glacier_cold_storage import GlacierColdStorage
from services.data_lifecycle.infrastructure.s3_file_storage import S3FileStorage
from shared_kernel.job_id import JobId
from shared_kernel.user_id import UserId

logger = get_logger(__name__)
app = FastAPI(title="Data Lifecycle - Archive Webhook")


def _is_user_still_free(user_id):
    """
    Calls Identity to check the user's current role - fixed now that
    Identity exists (this used to always return True as a placeholder).
    A user who upgraded to Premium after job submission but before this
    webhook fires should be skipped rather than archived.
    :param user_id: ID of the job's owner
    :return: True if the user should be treated as free-tier
    """
    identity_base_url = get_env("IDENTITY_SERVICE_URL", required=True)
    try:
        response = requests.get(f"{identity_base_url}/identity/profile/{user_id.value}", headers=service_headers(user_id), timeout=5)
        response.raise_for_status()
        return response.json()["role"] == "free_user"
    except requests.RequestException as e:
        logger.error(f"identity service error while checking role for {user_id.value}: {e}")
        # Fail safe in the direction that matters more: wrongly archiving a
        # premium user's data breaks a real promise to them ("Premium users
        # will always have all their data available"). Wrongly skipping a
        # free user's archive just means their file sits in S3 a bit longer
        # than intended - a minor cost, not a broken guarantee. So when we
        # can't confirm the role, assume premium and skip archiving.
        return False


def _build_use_case():
    """
    :return: an ArchiveFreeUserResult use case wired up from environment config
    """
    region = get_env("AWS_REGION_NAME", default="us-east-1")
    return ArchiveFreeUserResult(
        archive_repository=DynamoDbArchiveRepository(
            dynamodb_resource(region),
            get_env("AWS_DYNAMODB_ARCHIVE_TABLE", required=True),
            get_env("AWS_DYNAMODB_ARCHIVE_INDEX", required=True),
        ),
        cold_storage=GlacierColdStorage(s3_client(region)),
        file_storage=S3FileStorage(s3_client(region)),
        archive_bucket=get_env("AWS_S3_ARCHIVE_BUCKET", required=True),
    )


@app.get("/")
def home():
    """Health check endpoint."""
    return {"message": "Data Lifecycle archive webhook - POST notifications to /archive"}


@app.post("/archive")
def archive(body=Depends(read_sns_message)):
    """
    Handles an SNS notification (subscription confirmation or an actual
    archive-eligible job event, published once a job's retention window
    expires) and archives the result file if the user is still free-tier.
    :param body: verified SNS message (injected)
    :return: a status response
    """
    if confirm_if_subscription_confirmation(body):
        return {"message": "subscription confirmed"}

    if body.get("Type") != "Notification":
        return {"message": "ignored"}

    data = json.loads(body["Message"])
    user_id = UserId.from_string(data["user_id"])

    if not _is_user_still_free(user_id):
        logger.info(f"user {user_id.value} is premium, skipping archive for job {data['job_id']}")
        return {"message": "skipped - user is premium"}

    use_case = _build_use_case()
    error = use_case.execute(
        job_id=JobId.from_string(data["job_id"]),
        user_id=user_id,
        results_bucket=data["results_bucket"],
        s3_key_result_file=data["s3_key_result_file"],
    )
    if error:
        logger.error(error)
        return {"message": f"error: {error}"}

    return {"message": "archived"}

### EOF
