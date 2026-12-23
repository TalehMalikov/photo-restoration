# test_sns_subscription_event_publisher.py
#
# Integration test for SnsSubscriptionEventPublisher against moto's
# simulated SNS, verified by actually reading the delivered message back
# via an SQS subscription.
#
# Author: Taleh Malikov
##

import json

import boto3
import pytest
from moto import mock_aws

from services.billing.infrastructure.sns_subscription_event_publisher import SnsSubscriptionEventPublisher
from shared_kernel.user_id import UserId


@pytest.fixture
def wiring():
    with mock_aws():
        sns = boto3.resource("sns", region_name="us-east-1")
        sqs = boto3.client("sqs", region_name="us-east-1")

        topic = sns.create_topic(Name="subscription-activated")
        queue = sqs.create_queue(QueueName="subscription-activated-listener")
        queue_arn = sqs.get_queue_attributes(QueueUrl=queue["QueueUrl"], AttributeNames=["QueueArn"])["Attributes"][
            "QueueArn"
        ]
        topic.subscribe(Protocol="sqs", Endpoint=queue_arn)

        publisher = SnsSubscriptionEventPublisher(sns, topic_arn=topic.arn)
        yield publisher, sqs, queue["QueueUrl"]


def test_publish_subscription_activated_delivers_the_user_id(wiring):
    publisher, sqs, queue_url = wiring
    user_id = UserId.from_string("u1")

    error = publisher.publish_subscription_activated(user_id)
    assert error is None

    response = sqs.receive_message(QueueUrl=queue_url, MaxNumberOfMessages=1, WaitTimeSeconds=1)
    messages = response.get("Messages", [])
    assert len(messages) == 1

    payload = json.loads(json.loads(messages[0]["Body"])["Message"])
    assert payload["user_id"] == "u1"

### EOF
