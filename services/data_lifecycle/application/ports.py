# ports.py
#
# Outbound ports: ColdStorage (Glacier), FileStorage (S3)
#
# Author: Taleh Malikov
##

from abc import ABC, abstractmethod


class ColdStorage(ABC):
    """Archives and retrieves objects in low-cost, high-latency storage (S3's Glacier storage class)."""

    @abstractmethod
    def archive(self, archive_bucket, archive_id, data):
        """
        :param archive_bucket: bucket archives are kept in
        :param archive_id: ID to store the archive under
        :param data: bytes to archive
        :return: error message on failure, or None on success
        """
        ...

    @abstractmethod
    def begin_retrieval(self, archive_bucket, archive_id, tier):
        """
        Starts an asynchronous retrieval. The bucket announces completion on
        the restore topic, which is what triggers the restore Lambda.
        :param archive_bucket: bucket archives are kept in
        :param archive_id: ID of the archive to retrieve
        :param tier: RetrievalTier to request (Expedited or Standard)
        :return: error message on failure, or None on success
        """
        ...

    @abstractmethod
    def read_retrieved(self, archive_bucket, archive_id):
        """
        :param archive_bucket: bucket archives are kept in
        :param archive_id: ID of an archive whose retrieval has completed
        :return: (error message, None) on failure, or (None, bytes) on success
        """
        ...

    @abstractmethod
    def delete_archive(self, archive_bucket, archive_id):
        """
        :param archive_bucket: bucket archives are kept in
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
