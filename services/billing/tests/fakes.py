# fakes.py
#
# In-memory fakes for Billing's outbound ports, used by unit tests
#
# Author: Taleh Malikov
##


class FakeSubscriptionRepository:
    """In-memory stand-in for SubscriptionRepository."""

    def __init__(self):
        self.subscriptions = {}

    def save(self, subscription):
        self.subscriptions[subscription.user_id.value] = subscription
        return None

    def get_by_user_id(self, user_id):
        return None, self.subscriptions.get(user_id.value)


class FakePaymentProvider:
    """
    In-memory stand-in for PaymentProvider. Set `fail_customer_creation` or
    `fail_subscription_creation` to True before a test to simulate Stripe declining.
    """

    def __init__(self):
        self.customers = {}
        self.subscriptions = {}
        self.fail_customer_creation = False
        self.fail_subscription_creation = False
        self._next_customer_id = 0
        self._next_subscription_id = 0

    def create_customer(self, email, name, payment_token):
        if self.fail_customer_creation:
            return "card declined", None
        self._next_customer_id += 1
        customer_id = f"cus_{self._next_customer_id}"
        self.customers[customer_id] = {"email": email, "name": name}
        return None, customer_id

    def create_subscription(self, customer_id, price_id):
        if self.fail_subscription_creation:
            return "subscription creation failed", None
        self._next_subscription_id += 1
        subscription_id = f"sub_{self._next_subscription_id}"
        self.subscriptions[subscription_id] = {"customer_id": customer_id, "price_id": price_id}
        return None, subscription_id


class FakeEventPublisher:
    """In-memory stand-in for EventPublisher. Set `fail = True` to simulate a publish failure."""

    def __init__(self):
        self.published = []
        self.fail = False

    def publish_subscription_activated(self, user_id):
        if self.fail:
            return "sns publish failed"
        self.published.append(user_id)
        return None

### EOF
