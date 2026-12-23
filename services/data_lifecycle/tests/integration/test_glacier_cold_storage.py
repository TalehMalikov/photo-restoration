# test_glacier_cold_storage.py
#
# Integration tests for GlacierColdStorage against moto's simulated
# Glacier. Note this is exactly the piece docker-compose's local
# LocalStack stack *can't* exercise (Glacier is LocalStack Pro-only) -
# moto has no such restriction, so it's covered here instead.
#
# Author: Taleh Malikov
##

import boto3
import pytest
from moto import mock_aws

from services.data_lifecycle.domain.value_objects import RetrievalTier
from services.data_lifecycle.infrastructure.glacier_cold_storage import GlacierColdStorage

VAULT_NAME = "photo-archive-test"


@pytest.fixture
def cold_storage():
    with mock_aws():
        client = boto3.client("glacier", region_name="us-east-1")
        client.create_vault(vaultName=VAULT_NAME)
        yield GlacierColdStorage(client)


def test_archive_returns_an_archive_id(cold_storage):
    error, archive_id = cold_storage.archive(vault_name=VAULT_NAME, data=b"result file contents")
    assert error is None
    assert archive_id


def test_initiate_retrieval_returns_a_job_id(cold_storage):
    _, archive_id = cold_storage.archive(vault_name=VAULT_NAME, data=b"result file contents")

    error, job_id = cold_storage.initiate_retrieval(
        vault_name=VAULT_NAME,
        archive_id=archive_id,
        tier=RetrievalTier.EXPEDITED,
        sns_topic="arn:aws:sns:us-east-1:123456789012:photo-restore",
        description="job-1",
    )
    assert error is None
    assert job_id


def test_delete_archive_succeeds(cold_storage):
    _, archive_id = cold_storage.archive(vault_name=VAULT_NAME, data=b"result file contents")

    error = cold_storage.delete_archive(vault_name=VAULT_NAME, archive_id=archive_id)
    assert error is None

### EOF
