# test_create_subscription.py
#
# Unit tests for CreateSubscription
#
# Author: Taleh Malikov
##

from shared_kernel.user_id import UserId
from services.billing.application.create_subscription import CreateSubscription
from services.billing.tests.fakes import FakeEventPublisher, FakePaymentProvider, FakeSubscriptionRepository


def make_use_case(subscription_repository=None, payment_provider=None, event_publisher=None):
    """Builds a CreateSubscription with fakes, letting a test override just the one it cares about."""
    return CreateSubscription(
        subscription_repository=subscription_repository or FakeSubscriptionRepository(),
        payment_provider=payment_provider or FakePaymentProvider(),
        event_publisher=event_publisher or FakeEventPublisher(),
        price_id="price_premium",
    )


def test_creates_customer_subscription_and_publishes_event():
    """A successful subscription creates the Stripe customer/subscription, saves the record, and publishes the event."""
    subscription_repository = FakeSubscriptionRepository()
    event_publisher = FakeEventPublisher()
    use_case = make_use_case(subscription_repository=subscription_repository, event_publisher=event_publisher)

    error = use_case.execute(user_id=UserId.from_string("user-1"), email="taleh@example.com", name="Taleh", payment_token="tok_visa")

    assert error is None
    assert "user-1" in subscription_repository.subscriptions
    assert len(event_publisher.published) == 1


def test_returns_error_if_customer_creation_fails():
    """If Stripe declines the card, nothing is saved and no subscription is attempted."""
    payment_provider = FakePaymentProvider()
    payment_provider.fail_customer_creation = True
    subscription_repository = FakeSubscriptionRepository()
    use_case = make_use_case(subscription_repository=subscription_repository, payment_provider=payment_provider)

    error = use_case.execute(user_id=UserId.from_string("user-1"), email="taleh@example.com", name="Taleh", payment_token="tok_bad")

    assert error is not None
    assert len(subscription_repository.subscriptions) == 0
    assert len(payment_provider.subscriptions) == 0


def test_returns_error_if_subscription_creation_fails():
    """If the customer is created but the subscription itself fails, nothing is saved."""
    payment_provider = FakePaymentProvider()
    payment_provider.fail_subscription_creation = True
    subscription_repository = FakeSubscriptionRepository()
    use_case = make_use_case(subscription_repository=subscription_repository, payment_provider=payment_provider)

    error = use_case.execute(user_id=UserId.from_string("user-1"), email="taleh@example.com", name="Taleh", payment_token="tok_visa")

    assert error is not None
    assert len(subscription_repository.subscriptions) == 0


def test_succeeds_even_if_event_publish_fails():
    """A notification failure doesn't get reported as if the subscription itself failed."""
    event_publisher = FakeEventPublisher()
    event_publisher.fail = True
    subscription_repository = FakeSubscriptionRepository()
    use_case = make_use_case(subscription_repository=subscription_repository, event_publisher=event_publisher)

    error = use_case.execute(user_id=UserId.from_string("user-1"), email="taleh@example.com", name="Taleh", payment_token="tok_visa")

    assert error is None
    assert "user-1" in subscription_repository.subscriptions

### EOF
