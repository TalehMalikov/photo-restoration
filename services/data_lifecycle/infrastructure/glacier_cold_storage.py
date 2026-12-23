# glacier_cold_storage.py
#
# ColdStorage implementation backed by Glacier
#
# Author: Taleh Malikov
##

from botocore.exceptions import ClientError

from services.data_lifecycle.application.ports import ColdStorage


class GlacierColdStorage(ColdStorage):
    """ColdStorage implementation backed by Glacier."""

    def __init__(self, glacier_client):
        """
        :param glacier_client: boto3 Glacier client
        """
        self.glacier = glacier_client

    def archive(self, vault_name, data):
        """
        :param vault_name: destination Glacier vault
        :param data: bytes to archive
        :return: error message on failure, or the new archive ID on success
        """
        try:
            response = self.glacier.upload_archive(vaultName=vault_name, body=data)
            return None, response["archiveId"]
        except ClientError as e:
            return f"glacier archive error: {str(e)}", None

    def initiate_retrieval(self, vault_name, archive_id, tier, sns_topic, description):
        """
        :param vault_name: source Glacier vault
        :param archive_id: ID of the archive to retrieve
        :param tier: RetrievalTier to request
        :param sns_topic: ARN of the SNS topic Glacier should notify on completion
        :param description: text description attached to the retrieval job
        :return: error message on failure, or the retrieval job ID on success
        """
        try:
            response = self.glacier.initiate_job(
                vaultName=vault_name,
                jobParameters={
                    "Type": "archive-retrieval",
                    "ArchiveId": archive_id,
                    "Tier": tier.value,
                    "SNSTopic": sns_topic,
                    "Description": description,
                },
            )
            return None, response["jobId"]
        except ClientError as e:
            return f"glacier initiate_job error ({tier.value}): {str(e)}", None

    def get_retrieval_output(self, vault_name, glacier_job_id):
        """
        :param vault_name: source Glacier vault
        :param glacier_job_id: ID of the completed retrieval job
        :return: error message on failure, or the retrieved bytes on success
        """
        try:
            response = self.glacier.get_job_output(vaultName=vault_name, jobId=glacier_job_id)
            return None, response["body"].read()
        except ClientError as e:
            return f"glacier get_job_output error: {str(e)}", None

    def delete_archive(self, vault_name, archive_id):
        """
        :param vault_name: Glacier vault the archive lives in
        :param archive_id: ID of the archive to delete
        :return: error message on failure, or None on success
        """
        try:
            self.glacier.delete_archive(vaultName=vault_name, archiveId=archive_id)
            return None
        except ClientError as e:
            return f"glacier delete_archive error: {str(e)}"

### EOF
