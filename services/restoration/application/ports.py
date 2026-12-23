# ports.py
#
# Outbound ports required by Restoration use cases: MessagePublisher, FileStorage
#
# Author: Taleh Malikov
##

from abc import ABC, abstractmethod


class JobEventPublisher(ABC):
    """Publishes job lifecycle events for other services to react to."""

    @abstractmethod
    def publish_job_submitted(self, job):
        """
        Announces that a job was submitted and is ready to be processed.
        :param job: the newly submitted Job
        :return: error message on failure, or None on success
        """
        ...

    @abstractmethod
    def publish_job_completed(self, job):
        """
        Announces that a job finished successfully - Notification reacts to
        this to email the job's owner.
        :param job: the completed Job
        :return: error message on failure, or None on success
        """
        ...


class ArchiveScheduler(ABC):
    """Schedules the free-tier archive-eligibility check for a completed job (see ADR-003)."""

    @abstractmethod
    def schedule_archive_check(self, job_id, user_id, results_bucket, s3_key_result_file, delay_seconds):
        """
        Creates a one-time schedule that fires once the job's retention
        window has passed. Data Lifecycle's archive webhook decides at
        fire-time whether the user is still free-tier - this just starts
        the clock, unconditionally, for every completed job.
        :param job_id: ID of the completed job
        :param user_id: ID of the job's owner
        :param results_bucket: S3 bucket the result file lives in
        :param s3_key_result_file: S3 key of the result file
        :param delay_seconds: seconds to wait before firing
        :return: error message on failure, or None on success
        """
        ...


class FileStorage(ABC):
    """Reads/writes job files in object storage (S3)."""

    @abstractmethod
    def generate_upload_url(self, bucket, key, expires_in):
        """
        Builds a presigned POST policy for uploading a file from the browser.
        :param bucket: destination bucket
        :param key: destination object key
        :param expires_in: seconds until the policy expires
        :return: error message on failure, or the presigned POST dict on success
        """
        ...

    @abstractmethod
    def generate_download_url(self, bucket, key, expires_in):
        """
        Builds a presigned GET URL for downloading a file.
        :param bucket: source bucket
        :param key: source object key
        :param expires_in: seconds until the URL expires
        :return: error message on failure, or the presigned URL on success
        """
        ...

    @abstractmethod
    def exists(self, bucket, key):
        """
        :param bucket: bucket to look in
        :param key: object key
        :return: (error message, None) on failure, or (None, True/False) on success
        """
        ...

    @abstractmethod
    def read_text(self, bucket, key):
        """
        Reads a text file's contents directly (used for log files).
        :param bucket: source bucket
        :param key: source object key
        :return: error message on failure, or the file's text contents on success
        """
        ...

    @abstractmethod
    def read_bytes(self, bucket, key):
        """
        Reads an object's raw bytes (used by the worker to fetch the uploaded photo).
        :param bucket: source bucket
        :param key: source object key
        :return: error message on failure, or the object's bytes on success
        """
        ...

    @abstractmethod
    def write_bytes(self, bucket, key, data, content_type):
        """
        Writes raw bytes to an object (used by the worker to upload the restored photo).
        :param bucket: destination bucket
        :param key: destination object key
        :param data: bytes to write
        :param content_type: MIME type browsers should see when downloading it
        :return: error message on failure, or None on success
        """
        ...

    @abstractmethod
    def write_text(self, bucket, key, content):
        """
        Writes text content to an object (used by the worker to upload log files).
        :param bucket: destination bucket
        :param key: destination object key
        :param content: text content to write
        :return: error message on failure, or None on success
        """
        ...

### EOF
