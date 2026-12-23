# glacier_cold_storage.py
#
# ColdStorage implementation backed by S3's Glacier Flexible Retrieval
# storage class (AWS closed the older vault-based Glacier API to new
# customers - see docs/architecture/adr-006)
#
# Author: Taleh Malikov
##

from botocore.exceptions import ClientError

from services.data_lifecycle.application.ports import ColdStorage

# How long the retrieved copy stays readable. The restore Lambda copies it
# back within seconds, so one day (the minimum) is plenty.
RETRIEVED_COPY_DAYS = 1


class GlacierColdStorage(ColdStorage):
    """ColdStorage implementation backed by S3 objects in the GLACIER storage class."""

    def __init__(self, s3_client):
        """
        :param s3_client: boto3 S3 client
        """
        self.s3 = s3_client

    def archive(self, archive_bucket, archive_id, data):
        """
        :param archive_bucket: bucket archives are kept in
        :param archive_id: ID to store the archive under
        :param data: bytes to archive
        :return: error message on failure, or None on success
        """
        try:
            self.s3.put_object(Bucket=archive_bucket, Key=archive_id, Body=data, StorageClass="GLACIER")
            return None
        except ClientError as e:
            return f"glacier archive error: {str(e)}"

    def begin_retrieval(self, archive_bucket, archive_id, tier):
        """
        :param archive_bucket: bucket archives are kept in
        :param archive_id: ID of the archive to retrieve
        :param tier: RetrievalTier to request
        :return: error message on failure, or None on success
        """
        try:
            self.s3.restore_object(
                Bucket=archive_bucket,
                Key=archive_id,
                RestoreRequest={"Days": RETRIEVED_COPY_DAYS, "GlacierJobParameters": {"Tier": tier.value}},
            )
            return None
        except ClientError as e:
            # SNS can deliver the same upgrade twice; the first one is already doing the work.
            if e.response["Error"]["Code"] == "RestoreAlreadyInProgress":
                return None
            return f"glacier retrieval error ({tier.value}): {str(e)}"

    def read_retrieved(self, archive_bucket, archive_id):
        """
        :param archive_bucket: bucket archives are kept in
        :param archive_id: ID of an archive whose retrieval has completed
        :return: (error message, None) on failure, or (None, bytes) on success
        """
        try:
            return None, self.s3.get_object(Bucket=archive_bucket, Key=archive_id)["Body"].read()
        except ClientError as e:
            return f"glacier read error: {str(e)}", None

    def delete_archive(self, archive_bucket, archive_id):
        """
        :param archive_bucket: bucket archives are kept in
        :param archive_id: ID of the archive to delete
        :return: error message on failure, or None on success
        """
        try:
            self.s3.delete_object(Bucket=archive_bucket, Key=archive_id)
            return None
        except ClientError as e:
            return f"glacier delete error: {str(e)}"

### EOF
