# s3_file_storage.py
#
# FileStorage implementation backed by S3
#
# Author: Taleh Malikov
##

from botocore.exceptions import ClientError

from services.restoration.application.ports import FileStorage


class S3FileStorage(FileStorage):
    """FileStorage implementation backed by S3."""

    def __init__(self, s3_client, presign_client=None):
        """
        :param s3_client: boto3 S3 client
        :param presign_client: client used only to sign browser-facing URLs, for
            when browsers reach S3 at a different address (the local stack).
            Defaults to s3_client.
        """
        self.s3 = s3_client
        self.presign = presign_client or s3_client

    def generate_upload_url(self, bucket, key, expires_in):
        """
        :param bucket: destination bucket
        :param key: destination object key
        :param expires_in: seconds until the policy expires
        :return: error message on failure, or the presigned POST dict on success
        """
        try:
            presigned_post = self.presign.generate_presigned_post(Bucket=bucket, Key=key, ExpiresIn=expires_in)
            return None, presigned_post
        except ClientError as e:
            return f"s3 presigned post error: {str(e)}", None

    def generate_download_url(self, bucket, key, expires_in):
        """
        :param bucket: source bucket
        :param key: source object key
        :param expires_in: seconds until the URL expires
        :return: error message on failure, or the presigned URL on success
        """
        try:
            url = self.presign.generate_presigned_url(
                "get_object", Params={"Bucket": bucket, "Key": key}, ExpiresIn=expires_in
            )
            return None, url
        except ClientError as e:
            return f"s3 presigned url error: {str(e)}", None

    def exists(self, bucket, key):
        """
        :param bucket: bucket to look in
        :param key: object key
        :return: (error message, None) on failure, or (None, True/False) on success
        """
        try:
            self.s3.head_object(Bucket=bucket, Key=key)
            return None, True
        except ClientError as e:
            if e.response["Error"]["Code"] in ("404", "NoSuchKey", "NotFound"):
                return None, False
            return f"s3 head error: {str(e)}", None

    def read_text(self, bucket, key):
        """
        :param bucket: source bucket
        :param key: source object key
        :return: error message on failure, or the file's text contents on success
        """
        try:
            response = self.s3.get_object(Bucket=bucket, Key=key)
            return None, response["Body"].read().decode("utf-8")
        except ClientError as e:
            return f"s3 read error: {str(e)}", None

    def read_bytes(self, bucket, key):
        """
        :param bucket: source bucket
        :param key: source object key
        :return: error message on failure, or the object's raw bytes on success
        """
        try:
            response = self.s3.get_object(Bucket=bucket, Key=key)
            return None, response["Body"].read()
        except ClientError as e:
            return f"s3 read error: {str(e)}", None

    def write_bytes(self, bucket, key, data, content_type):
        """
        :param bucket: destination bucket
        :param key: destination object key
        :param data: bytes to write
        :param content_type: MIME type to store with the object
        :return: error message on failure, or None on success
        """
        try:
            self.s3.put_object(Bucket=bucket, Key=key, Body=data, ContentType=content_type)
            return None
        except ClientError as e:
            return f"s3 write error: {str(e)}"

    def write_text(self, bucket, key, content):
        """
        :param bucket: destination bucket
        :param key: destination object key
        :param content: text content to write
        :return: error message on failure, or None on success
        """
        try:
            self.s3.put_object(Bucket=bucket, Key=key, Body=content.encode("utf-8"))
            return None
        except ClientError as e:
            return f"s3 write error: {str(e)}"

### EOF
