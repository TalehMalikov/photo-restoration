# s3_file_storage.py
#
# FileStorage implementation backed by S3
#
# Author: Taleh Malikov
##

from botocore.exceptions import ClientError

from services.data_lifecycle.application.ports import FileStorage


class S3FileStorage(FileStorage):
    """FileStorage implementation backed by S3."""

    def __init__(self, s3_client):
        """
        :param s3_client: boto3 S3 client
        """
        self.s3 = s3_client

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

    def write_bytes(self, bucket, key, data):
        """
        :param bucket: destination bucket
        :param key: destination object key
        :param data: bytes of the restored photo (always JPEG)
        :return: error message on failure, or None on success
        """
        try:
            self.s3.put_object(Bucket=bucket, Key=key, Body=data, ContentType="image/jpeg")
            return None
        except ClientError as e:
            return f"s3 write error: {str(e)}"

    def delete_object(self, bucket, key):
        """
        :param bucket: bucket to delete from
        :param key: object key to delete
        :return: error message on failure, or None on success
        """
        try:
            self.s3.delete_object(Bucket=bucket, Key=key)
            return None
        except ClientError as e:
            return f"s3 delete error: {str(e)}"

### EOF
