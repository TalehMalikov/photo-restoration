# test_glacier_cold_storage.py
#
# Integration tests for GlacierColdStorage against moto's simulated S3,
# which refuses to read a GLACIER object until it has been retrieved.
#
# Author: Taleh Malikov
##

import boto3
import pytest
from moto import mock_aws

from services.data_lifecycle.domain.value_objects import RetrievalTier
from services.data_lifecycle.infrastructure.glacier_cold_storage import GlacierColdStorage

BUCKET = "photo-archive-test"


@pytest.fixture
def cold_storage():
    with mock_aws():
        s3 = boto3.client("s3", region_name="us-east-1")
        s3.create_bucket(Bucket=BUCKET)
        yield GlacierColdStorage(s3)


def test_archive_must_be_retrieved_before_it_can_be_read(cold_storage):
    assert cold_storage.archive(archive_bucket=BUCKET, archive_id="job-1", data=b"photo") is None
    assert cold_storage.s3.head_object(Bucket=BUCKET, Key="job-1")["StorageClass"] == "GLACIER"

    error, data = cold_storage.read_retrieved(archive_bucket=BUCKET, archive_id="job-1")
    assert error is not None and data is None

    assert cold_storage.begin_retrieval(archive_bucket=BUCKET, archive_id="job-1", tier=RetrievalTier.EXPEDITED) is None
    assert cold_storage.read_retrieved(archive_bucket=BUCKET, archive_id="job-1") == (None, b"photo")


def test_retrieving_a_missing_archive_is_an_error(cold_storage):
    assert cold_storage.begin_retrieval(archive_bucket=BUCKET, archive_id="nope", tier=RetrievalTier.STANDARD)


def test_delete_archive(cold_storage):
    cold_storage.archive(archive_bucket=BUCKET, archive_id="job-1", data=b"photo")
    assert cold_storage.delete_archive(archive_bucket=BUCKET, archive_id="job-1") is None
    assert "Contents" not in cold_storage.s3.list_objects_v2(Bucket=BUCKET)

### EOF
