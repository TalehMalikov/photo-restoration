# create_subscription.py
#
# CreateSubscription use case; emits SubscriptionActivated event
#
# Author: Taleh Malikov
##

from services.billing.domain.subscription import Subscription


class CreateSubscription:
    """
    Upgrades a user to Premium: creates a Stripe customer and subscription,
    saves the record, and announces the upgrade for other services to react to.
    """

    def __init__(self, subscription_repository, payment_provider, event_publisher, price_id):
        """
        :param subscription_repository: port used to save the subscription record
        :param payment_provider: port used to create the Stripe customer/subscription
        :param event_publisher: port used to announce the activation
        :param price_id: Stripe price ID for the Premium plan
        """
        self.subscription_repository = subscription_repository
        self.payment_provider = payment_provider
        self.event_publisher = event_publisher
        self.price_id = price_id

    def execute(self, user_id, email, name, payment_token):
        """
        :param user_id: ID of the subscribing user
        :param email: user's email address (passed to Stripe)
        :param name: user's name (passed to Stripe)
        :param payment_token: one-time payment token from the client
        :return: error message on failure, or None on success
        """
        error, customer_id = self.payment_provider.create_customer(email=email, name=name, payment_token=payment_token)
        if error:
            return error

        error, subscription_id = self.payment_provider.create_subscription(customer_id=customer_id, price_id=self.price_id)
        if error:
            return error

        subscription = Subscription.activate(
            user_id=user_id, stripe_customer_id=customer_id, stripe_subscription_id=subscription_id
        )
        error = self.subscription_repository.save(subscription)
        if error:
            return error

        # Best-effort, deliberately not returned as this use case's error:
        # the customer has already been charged and the subscription is
        # already saved at this point, so a notification failure shouldn't
        # be reported back as if the subscription itself failed - that would
        # tell a successfully-charged user that something went wrong. A real
        # deployment would want a retry/dead-letter mechanism for this step;
        # for now we just don't let it block the response.
        self.event_publisher.publish_subscription_activated(user_id)

        return None

### EOF
