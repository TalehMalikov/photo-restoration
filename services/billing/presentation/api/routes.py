# routes.py
#
# FastAPI routes for the subscribe/upgrade flow
#
# Author: Taleh Malikov
##

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel

from common.aws_clients import dynamodb_resource, sns_resource
from common.config import get_env
from services.billing.application.create_subscription import CreateSubscription
from services.billing.infrastructure.dynamodb_subscription_repository import DynamoDbSubscriptionRepository
from services.billing.infrastructure.sns_subscription_event_publisher import SnsSubscriptionEventPublisher
from services.billing.infrastructure.stripe_payment_provider import StripePaymentProvider
from shared_kernel.user_id import UserId

router = APIRouter(prefix="/billing", tags=["billing"])


class SubscribeRequest(BaseModel):
    """Request body for POST /billing/subscribe."""

    email: str
    name: str
    payment_token: str


def get_current_user_id(x_user_id: str = Header(...)):
    """
    Same placeholder as Restoration's - assumes an upstream auth gateway
    validated the caller and injected a trusted user-ID header.
    :param x_user_id: caller-supplied user ID header
    :return: a UserId
    """
    return UserId.from_string(x_user_id)


def get_use_case():
    """
    :return: a CreateSubscription use case wired up from environment config
    """
    region = get_env("AWS_REGION_NAME", default="us-east-1")
    return CreateSubscription(
        subscription_repository=DynamoDbSubscriptionRepository(
            dynamodb_resource(region), get_env("AWS_DYNAMODB_SUBSCRIPTIONS_TABLE", required=True)
        ),
        payment_provider=StripePaymentProvider(get_env("STRIPE_SECRET_KEY", required=True)),
        event_publisher=SnsSubscriptionEventPublisher(
            sns_resource(region), get_env("AWS_SNS_SUBSCRIPTION_ACTIVATED_TOPIC", required=True)
        ),
        price_id=get_env("STRIPE_PRICE_ID", required=True),
    )


@router.post("/subscribe")
def subscribe(request: SubscribeRequest, user_id=Depends(get_current_user_id), use_case=Depends(get_use_case)):
    """
    Upgrades the authenticated user to Premium.
    :param request: email, name, and Stripe payment token from the client
    :param user_id: authenticated user (injected)
    :param use_case: CreateSubscription use case (injected)
    :return: confirmation of the upgrade
    """
    error = use_case.execute(user_id=user_id, email=request.email, name=request.name, payment_token=request.payment_token)
    if error:
        raise HTTPException(status_code=400, detail=error)

    return {"message": "subscription activated"}

### EOF
