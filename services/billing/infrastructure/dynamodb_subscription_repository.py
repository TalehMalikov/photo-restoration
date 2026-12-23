# dynamodb_subscription_repository.py
#
# SubscriptionRepository implementation backed by DynamoDB
#
# Author: Taleh Malikov
##

from botocore.exceptions import ClientError

from shared_kernel.user_id import UserId
from services.billing.domain.subscription import Subscription, SubscriptionStatus


def _to_item(subscription):
    """
    :param subscription: a Subscription entity
    :return: its DynamoDB item representation
    """
    return {
        "user_id": subscription.user_id.value,
        "stripe_customer_id": subscription.stripe_customer_id,
        "stripe_subscription_id": subscription.stripe_subscription_id,
        "subscription_status": subscription.status.value,
    }


def _to_subscription(item):
    """
    :param item: a DynamoDB item
    :return: the Subscription entity it represents
    """
    return Subscription(
        user_id=UserId.from_string(item["user_id"]),
        stripe_customer_id=item["stripe_customer_id"],
        stripe_subscription_id=item["stripe_subscription_id"],
        status=SubscriptionStatus(item["subscription_status"]),
    )


class DynamoDbSubscriptionRepository:
    """SubscriptionRepository implementation backed by DynamoDB."""

    def __init__(self, dynamodb, table_name):
        """
        :param dynamodb: boto3 DynamoDB resource
        :param table_name: name of the subscriptions table
        """
        self.table = dynamodb.Table(table_name)

    def save(self, subscription):
        """
        :param subscription: the Subscription to save
        :return: error message on failure, or None on success
        """
        try:
            self.table.put_item(Item=_to_item(subscription))
            return None
        except ClientError as e:
            return f"dynamodb save error: {str(e)}"

    def get_by_user_id(self, user_id):
        """
        :param user_id: ID of the user whose subscription to fetch
        :return: (error message, None) on failure, or (None, Subscription or None) on success
        """
        try:
            response = self.table.get_item(Key={"user_id": user_id.value})
            item = response.get("Item")
            return None, (_to_subscription(item) if item else None)
        except ClientError as e:
            return f"dynamodb get error: {str(e)}", None

### EOF
