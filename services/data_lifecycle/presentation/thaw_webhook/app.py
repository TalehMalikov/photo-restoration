# app.py
#
# Flask/FastAPI webhook entrypoint for thaw requests
#
# Author: Taleh Malikov
##

import json

from fastapi import Depends, FastAPI

from common.aws_clients import dynamodb_resource, s3_client
from common.config import get_env
from common.logging import get_logger
from common.sns_messages import read_sns_message
from common.sns_subscriptions import confirm_if_subscription_confirmation
from services.data_lifecycle.application.initiate_thaw import InitiateThaw
from services.data_lifecycle.infrastructure.dynamodb_archive_repository import DynamoDbArchiveRepository
from services.data_lifecycle.infrastructure.glacier_cold_storage import GlacierColdStorage
from shared_kernel.user_id import UserId

logger = get_logger(__name__)
app = FastAPI(title="Data Lifecycle - Thaw Webhook")


def _build_use_case():
    """
    :return: an InitiateThaw use case wired up from environment config
    """
    region = get_env("AWS_REGION_NAME", default="us-east-1")
    return InitiateThaw(
        archive_repository=DynamoDbArchiveRepository(
            dynamodb_resource(region),
            get_env("AWS_DYNAMODB_ARCHIVE_TABLE", required=True),
            get_env("AWS_DYNAMODB_ARCHIVE_INDEX", required=True),
        ),
        cold_storage=GlacierColdStorage(s3_client(region)),
        archive_bucket=get_env("AWS_S3_ARCHIVE_BUCKET", required=True),
    )


@app.get("/")
def home():
    """Health check endpoint."""
    return {"message": "Data Lifecycle thaw webhook - POST notifications to /thaw"}


@app.post("/thaw")
def thaw(body=Depends(read_sns_message)):
    """
    Handles an SNS notification announcing a user upgraded to Premium
    (published by Billing), and starts thawing all of that user's
    archived results.
    :param body: verified SNS message (injected)
    :return: a status response
    """
    if confirm_if_subscription_confirmation(body):
        return {"message": "subscription confirmed"}

    if body.get("Type") != "Notification":
        return {"message": "ignored"}

    data = json.loads(body["Message"])
    user_id = UserId.from_string(data["user_id"])

    use_case = _build_use_case()
    error = use_case.execute(user_id)
    if error:
        logger.error(error)
        return {"message": f"error: {error}"}

    return {"message": "thaw initiated"}

### EOF
