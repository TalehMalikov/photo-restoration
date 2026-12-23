# archive_repository.py
#
# ArchiveRepository interface (port)
#
# Author: Taleh Malikov
##

from abc import ABC, abstractmethod


class ArchiveRepository(ABC):
    """Persistence contract for ArchivedResult aggregates, implemented in infrastructure/."""

    @abstractmethod
    def save(self, archived_result):
        """
        :param archived_result: the ArchivedResult to save
        :return: error message on failure, or None on success
        """
        ...

    @abstractmethod
    def get_by_job_id(self, job_id):
        """
        :param job_id: ID of the job whose archive record to fetch
        :return: (error message, None) on failure, or (None, ArchivedResult or None) on success
        """
        ...

    @abstractmethod
    def list_by_user(self, user_id):
        """
        :param user_id: ID of the user whose archived results to list
        :return: (error message, None) on failure, or (None, list of ArchivedResults) on success
        """
        ...

    @abstractmethod
    def update(self, archived_result):
        """
        :param archived_result: the ArchivedResult with updated fields
        :return: error message on failure, or None on success
        """
        ...

    @abstractmethod
    def delete(self, job_id):
        """
        Removes the archive record entirely - called once a restore completes
        and the file is back in S3, so there's nothing left to track.
        :param job_id: ID of the job whose archive record to delete
        :return: error message on failure, or None on success
        """
        ...

### EOF
