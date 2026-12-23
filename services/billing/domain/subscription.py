# subscription.py
#
# Subscription entity tied to a payment-provider customer ID
#
# Author: Taleh Malikov
##

from dataclasses import dataclass
from enum import Enum

from shared_kernel.user_id import UserId


class SubscriptionStatus(str, Enum):
    """Lifecycle states of a Subscription. Just ACTIVE for now - cancellation/downgrade isn't in scope yet."""

    ACTIVE = "ACTIVE"


@dataclass
class Subscription:
    """Ties a user to their Stripe customer/subscription IDs once they've upgraded to Premium."""

    user_id: UserId
    stripe_customer_id: str
    stripe_subscription_id: str
    status: SubscriptionStatus

    @staticmethod
    def activate(user_id, stripe_customer_id, stripe_subscription_id):
        """
        Creates a new Subscription in ACTIVE status, right after Stripe
        confirms the customer and subscription were created successfully.
        :param user_id: ID of the subscribing user
        :param stripe_customer_id: Stripe customer ID
        :param stripe_subscription_id: Stripe subscription ID
        :return: a new Subscription in ACTIVE status
        """
        return Subscription(
            user_id=user_id,
            stripe_customer_id=stripe_customer_id,
            stripe_subscription_id=stripe_subscription_id,
            status=SubscriptionStatus.ACTIVE,
        )

### EOF
