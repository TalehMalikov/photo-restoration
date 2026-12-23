# test_dynamodb_archive_repository.py
#
# Integration tests for DynamoDbArchiveRepository against moto's
# simulated DynamoDB.
#
# Author: Taleh Malikov
##

import boto3
import pytest
from moto import mock_aws

from services.data_lifecycle.domain.archived_result import ArchivedResult
from services.data_lifecycle.domain.value_objects import ArchivedResultStatus, RetrievalTier
from services.data_lifecycle.infrastructure.dynamodb_archive_repository import DynamoDbArchiveRepository
from shared_kernel.job_id import JobId
from shared_kernel.user_id import UserId

TABLE_NAME = "photo-archive-test"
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
        yield DynamoDbArchiveRepository(dynamodb, TABLE_NAME, USER_INDEX)


def _new_archived_result(user_id="u1"):
    return ArchivedResult.archive(
        job_id=JobId.new(),
        user_id=UserId.from_string(user_id),
        s3_key_result_file="u1/j1/result.jpg",
        glacier_archive_id="archive-id-1",
    )


def test_save_and_get_by_job_id_roundtrip(repository):
    archived = _new_archived_result()

    error = repository.save(archived)
    assert error is None

    error, fetched = repository.get_by_job_id(archived.job_id)
    assert error is None
    assert fetched.job_id == archived.job_id
    assert fetched.status == ArchivedResultStatus.ARCHIVED
    assert fetched.glacier_archive_id == "archive-id-1"
    assert fetched.retrieval_tier is None


def test_update_persists_thawing_transition(repository):
    archived = _new_archived_result()
    repository.save(archived)

    archived.begin_thaw(tier=RetrievalTier.EXPEDITED)
    error = repository.update(archived)
    assert error is None

    _, fetched = repository.get_by_job_id(archived.job_id)
    assert fetched.status == ArchivedResultStatus.THAWING
    assert fetched.retrieval_tier == RetrievalTier.EXPEDITED


def test_update_does_not_resurrect_a_deleted_record(repository):
    archived = _new_archived_result()
    repository.save(archived)
    repository.delete(archived.job_id)

    archived.begin_thaw(tier=RetrievalTier.EXPEDITED)
    assert repository.update(archived) is not None
    assert repository.get_by_job_id(archived.job_id) == (None, None)


def test_list_by_user_queries_the_gsi(repository):
    a1 = _new_archived_result(user_id="u1")
    a2 = _new_archived_result(user_id="u1")
    other = _new_archived_result(user_id="u2")
    for a in (a1, a2, other):
        repository.save(a)

    error, results = repository.list_by_user(UserId.from_string("u1"))
    assert error is None
    assert {r.job_id for r in results} == {a1.job_id, a2.job_id}


def test_delete_removes_the_record(repository):
    archived = _new_archived_result()
    repository.save(archived)

    error = repository.delete(archived.job_id)
    assert error is None

    _, fetched = repository.get_by_job_id(archived.job_id)
    assert fetched is None

### EOF
