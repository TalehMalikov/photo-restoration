# stripe_payment_provider.py
#
# PaymentProvider implementation backed by Stripe
#
# Author: Taleh Malikov
##

import stripe


class StripePaymentProvider:
    """PaymentProvider implementation backed by Stripe."""

    def __init__(self, api_key):
        """
        :param api_key: Stripe secret API key
        """
        self.api_key = api_key

    def create_customer(self, email, name, payment_token):
        """
        :param email: customer's email address
        :param name: customer's name
        :param payment_token: one-time payment token from the client
        :return: error message on failure, or the new customer ID on success
        """
        try:
            stripe.api_key = self.api_key
            customer = stripe.Customer.create(card=payment_token, email=email, name=name)
            return None, customer.id
        except stripe.error.StripeError as e:
            return f"stripe customer creation error: {e.user_message or str(e)}", None

    def create_subscription(self, customer_id, price_id):
        """
        :param customer_id: Stripe customer ID
        :param price_id: Stripe price ID for the plan
        :return: error message on failure, or the new subscription ID on success
        """
        try:
            stripe.api_key = self.api_key
            subscription = stripe.Subscription.create(customer=customer_id, items=[{"price": price_id}])
            return None, subscription.id
        except stripe.error.StripeError as e:
            return f"stripe subscription creation error: {e.user_message or str(e)}", None

### EOF
