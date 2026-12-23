# app.py
#
# Webhook entrypoint triggered by SubscriptionActivated notifications
#
# Author: Taleh Malikov
##

import json

import psycopg2
from fastapi import Depends, FastAPI

from common.config import get_env
from common.logging import get_logger
from common.sns_messages import read_sns_message
from common.sns_subscriptions import confirm_if_subscription_confirmation
from services.identity.application.upgrade_user_role import UpgradeUserRole
from services.identity.infrastructure.postgres_user_repository import PostgresUserRepository
from shared_kernel.user_id import UserId

logger = get_logger(__name__)
app = FastAPI(title="Identity - Subscription Webhook")


def _get_db_connection():
    """
    :return: a psycopg2 connection to the accounts database

    Opens a fresh connection per call - a real deployment would use a
    connection pool built once at app startup instead.
    """
    return psycopg2.connect(
        host=get_env("ACCOUNTS_DATABASE_HOST", required=True),
        dbname=get_env("ACCOUNTS_DATABASE_NAME", required=True),
        user=get_env("ACCOUNTS_DATABASE_USER", required=True),
        password=get_env("ACCOUNTS_DATABASE_PASSWORD", required=True),
    )


@app.get("/")
def home():
    """Health check endpoint."""
    return {"message": "Identity subscription webhook - POST notifications to /subscription-activated"}


@app.post("/subscription-activated")
def subscription_activated(body=Depends(read_sns_message)):
    """
    Handles Billing's SubscriptionActivated notification and upgrades the
    user's role to premium. This is the piece that closes the loop we
    discussed earlier: Billing publishes the event, this is what actually
    listens for it on Identity's side - without this endpoint, a payment
    could succeed in Stripe and never actually grant premium access.
    :param body: verified SNS message (injected)
    :return: a status response
    """
    if confirm_if_subscription_confirmation(body):
        return {"message": "subscription confirmed"}

    if body.get("Type") != "Notification":
        return {"message": "ignored"}

    data = json.loads(body["Message"])
    user_id = UserId.from_string(data["user_id"])

    use_case = UpgradeUserRole(user_repository=PostgresUserRepository(_get_db_connection()))
    error = use_case.execute(user_id)
    if error:
        logger.error(error)
        return {"message": f"error: {error}"}

    return {"message": "role upgraded"}

### EOF
