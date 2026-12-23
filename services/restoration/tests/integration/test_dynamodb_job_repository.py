# test_dynamodb_job_repository.py
#
# Integration tests for DynamoDbJobRepository against moto's simulated
# DynamoDB - unlike the unit tests (which exercise the application layer
# against FakeJobRepository), these exercise the actual boto3 calls the
# repository makes, so a mismatch between the item schema and how it's
# read back would be caught here even though the fakes could never catch it.
#
# Author: Taleh Malikov
##

from datetime import datetime, timezone

import boto3
import pytest
from moto import mock_aws

from services.restoration.domain.job import Job
from services.restoration.domain.value_objects import InputFile, JobStatus
from services.restoration.infrastructure.dynamodb_job_repository import DynamoDbJobRepository
from shared_kernel.job_id import JobId
from shared_kernel.user_id import UserId

TABLE_NAME = "photo-restorations-test"
USER_INDEX = "user-index"


@pytest.fixture
def repository():
    with mock_aws():
        dynamodb = boto3.resource("dynamodb", region_name="us-east-1")
        dynamodb.create_table(
            TableName=TABLE_NAME,
            KeySchema=[{"AttributeName": "job_id", "KeyType": "HASH"}],
            AttributeDefinitions=[
                {"AttributeName": "job_id", "AttributeType": "S"},
                {"AttributeName": "user_id", "AttributeType": "S"},
            ],
            GlobalSecondaryIndexes=[
                {
                    "IndexName": USER_INDEX,
                    "KeySchema": [{"AttributeName": "user_id", "KeyType": "HASH"}],
                    "Projection": {"ProjectionType": "ALL"},
                }
            ],
            BillingMode="PAY_PER_REQUEST",
        )
        yield DynamoDbJobRepository(dynamodb, TABLE_NAME, USER_INDEX)


def _new_job(user_id="u1"):
    input_file = InputFile(file_name="input.jpg", size_bytes=10, s3_bucket="inputs-bucket", s3_key="u1/j1/input.jpg")
    return Job.submit(
        job_id=JobId.new(),
        user_id=UserId.from_string(user_id),
        input_file=input_file,
        submit_time=datetime.now(timezone.utc),
    )


def test_save_and_get_by_id_roundtrip(repository):
    job = _new_job()

    error = repository.save(job)
    assert error is None

    error, fetched = repository.get_by_id(job.job_id)
    assert error is None
    assert fetched.job_id == job.job_id
    assert fetched.user_id == job.user_id
    assert fetched.status == JobStatus.PENDING
    assert fetched.input_file == job.input_file


def test_get_by_id_returns_none_when_missing(repository):
    error, fetched = repository.get_by_id(JobId.new())
    assert error is None
    assert fetched is None


def test_list_by_user_queries_the_gsi(repository):
    job1 = _new_job(user_id="u1")
    job2 = _new_job(user_id="u1")
    other_users_job = _new_job(user_id="u2")

    for job in (job1, job2, other_users_job):
        repository.save(job)

    error, jobs = repository.list_by_user(UserId.from_string("u1"))
    assert error is None
    assert {j.job_id for j in jobs} == {job1.job_id, job2.job_id}


def test_update_succeeds_when_expected_status_matches(repository):
    job = _new_job()
    repository.save(job)

    job.start()
    error = repository.update(job, expected_status=JobStatus.PENDING)
    assert error is None

    _, fetched = repository.get_by_id(job.job_id)
    assert fetched.status == JobStatus.RUNNING


def test_update_fails_when_expected_status_is_stale(repository):
    job = _new_job()
    repository.save(job)
    job.start()
    repository.update(job, expected_status=JobStatus.PENDING)  # PENDING -> RUNNING in storage

    # A second updater still believes the job is PENDING (e.g. it read it
    # before the transition above) - its conditional update should lose.
    error = repository.update(job, expected_status=JobStatus.PENDING)
    assert error == "job status changed since it was last read"

### EOF
