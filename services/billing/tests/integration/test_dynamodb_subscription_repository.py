# test_dynamodb_subscription_repository.py
#
# Integration tests for DynamoDbSubscriptionRepository against moto's
# simulated DynamoDB.
#
# Author: Taleh Malikov
##

import boto3
import pytest
from moto import mock_aws

from services.billing.domain.subscription import Subscription, SubscriptionStatus
from services.billing.infrastructure.dynamodb_subscription_repository import DynamoDbSubscriptionRepository
from shared_kernel.user_id import UserId

TABLE_NAME = "photo-subscriptions-test"


@pytest.fixture
def repository():
    with mock_aws():
        dynamodb = boto3.resource("dynamodb", region_name="us-east-1")
        dynamodb.create_table(
            TableName=TABLE_NAME,
            KeySchema=[{"AttributeName": "user_id", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "user_id", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
        yield DynamoDbSubscriptionRepository(dynamodb, TABLE_NAME)


def test_save_and_get_by_user_id_roundtrip(repository):
    subscription = Subscription.activate(
        user_id=UserId.from_string("u1"), stripe_customer_id="cus_123", stripe_subscription_id="sub_123"
    )

    error = repository.save(subscription)
    assert error is None

    error, fetched = repository.get_by_user_id(UserId.from_string("u1"))
    assert error is None
    assert fetched.stripe_customer_id == "cus_123"
    assert fetched.stripe_subscription_id == "sub_123"
    assert fetched.status == SubscriptionStatus.ACTIVE


def test_get_by_user_id_returns_none_when_missing(repository):
    error, fetched = repository.get_by_user_id(UserId.from_string("no-such-user"))
    assert error is None
    assert fetched is None

### EOF
