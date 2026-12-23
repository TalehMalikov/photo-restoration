# test_eventbridge_archive_scheduler.py
#
# Integration tests for EventBridgeArchiveScheduler against moto's
# simulated EventBridge Scheduler.
#
# Author: Taleh Malikov
##

import json

import boto3
import pytest
from moto import mock_aws

from services.restoration.infrastructure.eventbridge_archive_scheduler import EventBridgeArchiveScheduler
from shared_kernel.job_id import JobId
from shared_kernel.user_id import UserId

GROUP_NAME = "photo-archive-delay-test"
TOPIC_ARN = "arn:aws:sns:us-east-1:123456789012:photo-archive-eligible"
ROLE_ARN = "arn:aws:iam::123456789012:role/photo-scheduler-invocation"


@pytest.fixture
def scheduler():
    with mock_aws():
        client = boto3.client("scheduler", region_name="us-east-1")
        client.create_schedule_group(Name=GROUP_NAME)
        yield EventBridgeArchiveScheduler(
            client, schedule_group_name=GROUP_NAME, archive_eligible_topic_arn=TOPIC_ARN, scheduler_role_arn=ROLE_ARN
        ), client


def test_schedule_archive_check_creates_a_one_time_schedule(scheduler):
    archive_scheduler, client = scheduler
    job_id = JobId.new()
    user_id = UserId.from_string("u1")

    error = archive_scheduler.schedule_archive_check(
        job_id=job_id,
        user_id=user_id,
        results_bucket="photo-results",
        s3_key_result_file="u1/j1/result.jpg",
        delay_seconds=180,
    )
    assert error is None

    schedule = client.get_schedule(Name=f"archive-{job_id.value}", GroupName=GROUP_NAME)
    assert schedule["ScheduleExpression"].startswith("at(")
    assert schedule["ActionAfterCompletion"] == "DELETE"
    assert schedule["Target"]["Arn"] == TOPIC_ARN
    assert schedule["Target"]["RoleArn"] == ROLE_ARN

    payload = json.loads(schedule["Target"]["Input"])
    assert payload["job_id"] == job_id.value
    assert payload["user_id"] == user_id.value
    assert payload["results_bucket"] == "photo-results"
    assert payload["s3_key_result_file"] == "u1/j1/result.jpg"

### EOF
