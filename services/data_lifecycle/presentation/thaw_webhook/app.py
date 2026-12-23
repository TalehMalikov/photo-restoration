# app.py
#
# Flask/FastAPI webhook entrypoint for thaw requests
#
# Author: Taleh Malikov
##

import json

from fastapi import FastAPI, Request

from common.aws_clients import dynamodb_resource, glacier_client
from common.config import get_env
from common.logging import get_logger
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
        cold_storage=GlacierColdStorage(glacier_client(region)),
        vault_name=get_env("AWS_GLACIER_VAULT_NAME", required=True),
        restore_sns_topic=get_env("AWS_SNS_RESTORE_TOPIC", required=True),
    )


@app.get("/")
def home():
    """Health check endpoint."""
    return {"message": "Data Lifecycle thaw webhook - POST notifications to /thaw"}


@app.post("/thaw")
async def thaw(request: Request):
    """
    Handles an SNS notification announcing a user upgraded to Premium
    (published by Billing), and starts thawing all of that user's
    archived results.
    :param request: raw incoming request
    :return: a status response
    """
    body = await request.json()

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
