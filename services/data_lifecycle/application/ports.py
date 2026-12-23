# ports.py
#
# Outbound ports: ColdStorage (Glacier), FileStorage (S3)
#
# Author: Taleh Malikov
##

from abc import ABC, abstractmethod


class ColdStorage(ABC):
    """Archives and retrieves objects in low-cost, high-latency storage (Glacier)."""

    @abstractmethod
    def archive(self, vault_name, data):
        """
        :param vault_name: destination Glacier vault
        :param data: bytes to archive
        :return: error message on failure, or the new archive ID on success
        """
        ...

    @abstractmethod
    def initiate_retrieval(self, vault_name, archive_id, tier, sns_topic, description):
        """
        Starts an asynchronous retrieval job. Glacier notifies sns_topic when it's done.
        :param vault_name: source Glacier vault
        :param archive_id: ID of the archive to retrieve
        :param tier: RetrievalTier to request (Expedited or Standard)
        :param sns_topic: ARN of the SNS topic Glacier should notify on completion
        :param description: text description attached to the retrieval job (we use it to carry the job_id)
        :return: error message on failure, or the retrieval job ID on success
        """
        ...

    @abstractmethod
    def get_retrieval_output(self, vault_name, glacier_job_id):
        """
        :param vault_name: source Glacier vault
        :param glacier_job_id: ID of the completed retrieval job
        :return: error message on failure, or the retrieved bytes on success
        """
        ...

    @abstractmethod
    def delete_archive(self, vault_name, archive_id):
        """
        :param vault_name: Glacier vault the archive lives in
        :param archive_id: ID of the archive to delete
        :return: error message on failure, or None on success
        """
        ...


class FileStorage(ABC):
    """Reads/writes result files in object storage (S3)."""

    @abstractmethod
    def read_bytes(self, bucket, key):
        """
        :param bucket: source bucket
        :param key: source object key
        :return: error message on failure, or the object's raw bytes on success
        """
        ...

    @abstractmethod
    def write_bytes(self, bucket, key, data):
        """
        :param bucket: destination bucket
        :param key: destination object key
        :param data: bytes to write
        :return: error message on failure, or None on success
        """
        ...

    @abstractmethod
    def delete_object(self, bucket, key):
        """
        :param bucket: bucket to delete from
        :param key: object key to delete
        :return: error message on failure, or None on success
        """
        ...

### EOF
