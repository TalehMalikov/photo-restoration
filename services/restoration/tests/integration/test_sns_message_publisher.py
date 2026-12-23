# test_sns_message_publisher.py
#
# Integration tests for SnsJobEventPublisher against moto's simulated SNS.
# Subscribes an SQS queue to each topic so publishing can be verified by
# actually reading the delivered message back, not just by the publish
# call not raising.
#
# Author: Taleh Malikov
##

import json
from datetime import datetime, timezone

import boto3
import pytest
from moto import mock_aws

from services.restoration.domain.job import Job
from services.restoration.domain.value_objects import InputFile
from services.restoration.infrastructure.sns_message_publisher import SnsJobEventPublisher
from shared_kernel.job_id import JobId
from shared_kernel.user_id import UserId


@pytest.fixture
def wiring():
    with mock_aws():
        sns = boto3.resource("sns", region_name="us-east-1")
        sqs = boto3.client("sqs", region_name="us-east-1")

        job_requests_topic = sns.create_topic(Name="job-requests")
        job_completed_topic = sns.create_topic(Name="job-completed")

        requests_queue = sqs.create_queue(QueueName="job-requests-listener")
        completed_queue = sqs.create_queue(QueueName="job-completed-listener")
        requests_queue_arn = sqs.get_queue_attributes(
            QueueUrl=requests_queue["QueueUrl"], AttributeNames=["QueueArn"]
        )["Attributes"]["QueueArn"]
        completed_queue_arn = sqs.get_queue_attributes(
            QueueUrl=completed_queue["QueueUrl"], AttributeNames=["QueueArn"]
        )["Attributes"]["QueueArn"]

        job_requests_topic.subscribe(Protocol="sqs", Endpoint=requests_queue_arn)
        job_completed_topic.subscribe(Protocol="sqs", Endpoint=completed_queue_arn)

        publisher = SnsJobEventPublisher(
            sns, job_requests_topic_arn=job_requests_topic.arn, job_completed_topic_arn=job_completed_topic.arn
        )
        yield publisher, sqs, requests_queue["QueueUrl"], completed_queue["QueueUrl"]


def _receive_one(sqs, queue_url):
    response = sqs.receive_message(QueueUrl=queue_url, MaxNumberOfMessages=1, WaitTimeSeconds=1)
    messages = response.get("Messages", [])
    assert len(messages) == 1
    return json.loads(json.loads(messages[0]["Body"])["Message"])


def _new_job():
    input_file = InputFile(file_name="input.jpg", size_bytes=10, s3_bucket="inputs-bucket", s3_key="u1/j1/input.jpg")
    return Job.submit(
        job_id=JobId.new(), user_id=UserId.from_string("u1"), input_file=input_file, submit_time=datetime.now(timezone.utc)
    )


def test_publish_job_submitted_delivers_the_expected_payload(wiring):
    publisher, sqs, requests_queue_url, _ = wiring
    job = _new_job()

    error = publisher.publish_job_submitted(job)
    assert error is None

    payload = _receive_one(sqs, requests_queue_url)
    assert payload["job_id"] == job.job_id.value
    assert payload["user_id"] == job.user_id.value
    assert payload["s3_key_input_file"] == job.input_file.s3_key


def test_publish_job_completed_delivers_the_expected_payload(wiring):
    publisher, sqs, _, completed_queue_url = wiring
    job = _new_job()
    job.start()
    job.complete(s3_key_result_file="u1/j1/result.jpg", s3_key_log_file="u1/j1/log.txt", complete_time=datetime.now(timezone.utc))

    error = publisher.publish_job_completed(job)
    assert error is None

    payload = _receive_one(sqs, completed_queue_url)
    assert payload["job_id"] == job.job_id.value
    assert payload["user_id"] == job.user_id.value
    assert "complete_time" in payload

### EOF
