# test_subscription.py
#
# Unit tests for the Subscription entity
#
# Author: Taleh Malikov
##

from shared_kernel.user_id import UserId
from services.billing.domain.subscription import Subscription, SubscriptionStatus


def test_activate_creates_active_subscription():
    """A newly activated subscription is ACTIVE and carries the Stripe IDs it was given."""
    subscription = Subscription.activate(
        user_id=UserId.from_string("user-1"), stripe_customer_id="cus_1", stripe_subscription_id="sub_1"
    )
    assert subscription.status == SubscriptionStatus.ACTIVE
    assert subscription.stripe_customer_id == "cus_1"
    assert subscription.stripe_subscription_id == "sub_1"

### EOF
