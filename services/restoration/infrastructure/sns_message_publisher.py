# sns_message_publisher.py
#
# MessagePublisher implementation backed by SNS
#
# Author: Taleh Malikov
##

import json

from botocore.exceptions import ClientError

from services.restoration.application.ports import JobEventPublisher


class SnsJobEventPublisher(JobEventPublisher):
    """JobEventPublisher implementation backed by SNS."""

    def __init__(self, sns_resource, job_requests_topic_arn, job_completed_topic_arn):
        """
        :param sns_resource: boto3 SNS resource
        :param job_requests_topic_arn: ARN of the topic the Restoration worker polls for new submissions
        :param job_completed_topic_arn: ARN of the topic Notification reacts to for completion emails
        """
        self.job_requests_topic = sns_resource.Topic(job_requests_topic_arn)
        self.job_completed_topic = sns_resource.Topic(job_completed_topic_arn)

    def publish_job_submitted(self, job):
        """
        :param job: the newly submitted Job
        :return: error message on failure, or None on success
        """
        try:
            message = {
                "job_id": job.job_id.value,
                "user_id": job.user_id.value,
                "input_file_name": job.input_file.file_name,
                "s3_inputs_bucket": job.input_file.s3_bucket,
                "s3_key_input_file": job.input_file.s3_key,
            }
            self.job_requests_topic.publish(Message=json.dumps(message))
            return None
        except ClientError as e:
            return f"sns publish error: {str(e)}"

    def publish_job_completed(self, job):
        """
        :param job: the completed Job
        :return: error message on failure, or None on success
        """
        try:
            message = {
                "job_id": job.job_id.value,
                "user_id": job.user_id.value,
                "complete_time": job.complete_time.isoformat(),
            }
            self.job_completed_topic.publish(Message=json.dumps(message))
            return None
        except ClientError as e:
            return f"sns publish error: {str(e)}"

### EOF
