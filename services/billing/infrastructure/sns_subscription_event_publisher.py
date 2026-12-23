# sns_subscription_event_publisher.py
#
# EventPublisher implementation backed by SNS
#
# Author: Taleh Malikov
##

import json

from botocore.exceptions import ClientError


class SnsSubscriptionEventPublisher:
    """EventPublisher implementation backed by SNS."""

    def __init__(self, sns_resource, topic_arn):
        """
        :param sns_resource: boto3 SNS resource
        :param topic_arn: ARN of the subscription-activated SNS topic
        """
        self.topic = sns_resource.Topic(topic_arn)

    def publish_subscription_activated(self, user_id):
        """
        :param user_id: ID of the newly subscribed user
        :return: error message on failure, or None on success
        """
        try:
            self.topic.publish(Message=json.dumps({"user_id": user_id.value}))
            return None
        except ClientError as e:
            return f"sns publish error: {str(e)}"

### EOF
