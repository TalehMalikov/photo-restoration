# test_s3_file_storage.py
#
# Integration tests for S3FileStorage against moto's simulated S3.
#
# Author: Taleh Malikov
##

import boto3
import pytest
from moto import mock_aws

from services.restoration.infrastructure.s3_file_storage import S3FileStorage

BUCKET = "photo-inputs-test"


@pytest.fixture
def storage():
    with mock_aws():
        s3 = boto3.client("s3", region_name="us-east-1")
        s3.create_bucket(Bucket=BUCKET)
        yield S3FileStorage(s3)


def test_write_then_read_text_roundtrip(storage):
    error = storage.write_text(bucket=BUCKET, key="u1/j1/input.jpg", content="restoration log")
    assert error is None

    error, text = storage.read_text(bucket=BUCKET, key="u1/j1/input.jpg")
    assert error is None
    assert text == "restoration log"


def test_write_then_read_bytes_roundtrip(storage):
    photo = b"\xff\xd8\xff\x00not utf-8"
    assert storage.write_bytes(bucket=BUCKET, key="u1/j1/r.jpg", data=photo, content_type="image/jpeg") is None

    error, data = storage.read_bytes(bucket=BUCKET, key="u1/j1/r.jpg")
    assert error is None
    assert data == photo
    assert storage.s3.head_object(Bucket=BUCKET, Key="u1/j1/r.jpg")["ContentType"] == "image/jpeg"


def test_read_text_errors_when_key_missing(storage):
    error, text = storage.read_text(bucket=BUCKET, key="does/not/exist.jpg")
    assert error is not None
    assert text is None


def test_generate_upload_url_returns_a_usable_presigned_post(storage):
    error, presigned_post = storage.generate_upload_url(bucket=BUCKET, key="u1/j2/input.jpg", expires_in=300)
    assert error is None
    assert presigned_post["url"]
    assert "key" in presigned_post["fields"]


def test_generate_download_url_returns_a_url_for_an_existing_object(storage):
    storage.write_text(bucket=BUCKET, key="u1/j3/result.jpg", content="result")

    error, url = storage.generate_download_url(bucket=BUCKET, key="u1/j3/result.jpg", expires_in=300)
    assert error is None
    assert url.startswith("http")
    assert "u1/j3/result.jpg" in url

### EOF
