# ports.py
#
# Outbound ports: PaymentProvider, EventPublisher
#
# Author: Taleh Malikov
##

from abc import ABC, abstractmethod


class PaymentProvider(ABC):
    """Creates customers and subscriptions with the payment processor (Stripe)."""

    @abstractmethod
    def create_customer(self, email, name, payment_token):
        """
        :param email: customer's email address
        :param name: customer's name
        :param payment_token: one-time payment token from the client (e.g. Stripe.js)
        :return: error message on failure, or the new customer ID on success
        """
        ...

    @abstractmethod
    def create_subscription(self, customer_id, price_id):
        """
        :param customer_id: payment provider's customer ID
        :param price_id: ID of the pricing plan to subscribe to
        :return: error message on failure, or the new subscription ID on success
        """
        ...


class EventPublisher(ABC):
    """Publishes cross-service events."""

    @abstractmethod
    def publish_subscription_activated(self, user_id):
        """
        Announces that a user's subscription is now active, for Identity
        (role upgrade) and Data Lifecycle (thaw archived results) to react to.
        :param user_id: ID of the newly subscribed user
        :return: error message on failure, or None on success
        """
        ...

### EOF
