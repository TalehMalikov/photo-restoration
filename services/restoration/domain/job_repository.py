# job_repository.py
#
# JobRepository interface (port) - persistence contract for Job aggregates
#
# Author: Taleh Malikov
##

from abc import ABC, abstractmethod


class JobRepository(ABC):
    """Persistence contract for Job aggregates, implemented in infrastructure/."""

    @abstractmethod
    def save(self, job):
        """
        Saves a new job.
        :param job: the Job to save
        :return: error message on failure, or None on success
        """
        ...

    @abstractmethod
    def get_by_id(self, job_id):
        """
        :param job_id: ID of the job to fetch
        :return: error message on failure, or the Job (None if not found) on success
        """
        ...

    @abstractmethod
    def list_by_user(self, user_id):
        """
        :param user_id: ID of the user whose jobs to list
        :return: error message on failure, or a list of Jobs on success
        """
        ...

    @abstractmethod
    def update(self, job, expected_status):
        """
        Saves changes to a job, only if its stored status still matches
        expected_status. Mirrors the DynamoDB ConditionExpression check
        used in the original restorer webhook's update_job_status.
        :param job: the Job with updated fields
        :param expected_status: status the job is expected to currently have in storage
        :return: error message on failure (including a status mismatch), or None on success
        """
        ...

### EOF
