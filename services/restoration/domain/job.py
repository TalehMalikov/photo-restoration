# job.py
#
# Job aggregate: enforces valid state transitions and submission invariants
#
# Author: Taleh Malikov
##

from dataclasses import dataclass
from datetime import datetime

from shared_kernel.errors import DomainError
from shared_kernel.job_id import JobId
from shared_kernel.user_id import UserId
from services.restoration.domain.value_objects import InputFile, JobStatus


class InvalidJobTransitionError(DomainError):
    """Raised when a job status change isn't allowed from its current state."""


@dataclass
class Job:
    """
    A restoration job. Does not track archive/restore state - that belongs
    to Data Lifecycle's ArchivedResult, which references this job by ID.
    """

    job_id: JobId
    user_id: UserId
    input_file: InputFile
    status: JobStatus
    submit_time: datetime
    complete_time: datetime | None = None
    s3_key_result_file: str | None = None
    s3_key_log_file: str | None = None

    @staticmethod
    def submit(job_id, user_id, input_file, submit_time):
        """
        Creates a new job in PENDING status.
        :param job_id: pre-generated ID for the new job
        :param user_id: ID of the submitting user
        :param input_file: uploaded input file metadata
        :param submit_time: when the job was submitted
        :return: a new Job in PENDING status
        """
        return Job(
            job_id=job_id,
            user_id=user_id,
            input_file=input_file,
            status=JobStatus.PENDING,
            submit_time=submit_time,
        )

    def start(self):
        """
        Moves the job from PENDING to RUNNING.
        :raises InvalidJobTransitionError: if the job isn't PENDING
        """
        if self.status != JobStatus.PENDING:
            raise InvalidJobTransitionError(f"cannot start job in {self.status} status")
        self.status = JobStatus.RUNNING

    def complete(self, s3_key_result_file, s3_key_log_file, complete_time):
        """
        Moves the job from RUNNING to COMPLETED.
        :param s3_key_result_file: S3 key of the result file
        :param s3_key_log_file: S3 key of the log file
        :param complete_time: when the job finished
        :raises InvalidJobTransitionError: if the job isn't RUNNING
        """
        if self.status != JobStatus.RUNNING:
            raise InvalidJobTransitionError(f"cannot complete job in {self.status} status")
        self.status = JobStatus.COMPLETED
        self.s3_key_result_file = s3_key_result_file
        self.s3_key_log_file = s3_key_log_file
        self.complete_time = complete_time

    def fail(self):
        """
        Moves the job from RUNNING to FAILED.
        :raises InvalidJobTransitionError: if the job isn't RUNNING
        """
        if self.status != JobStatus.RUNNING:
            raise InvalidJobTransitionError(f"cannot fail job in {self.status} status")
        self.status = JobStatus.FAILED

    def is_owned_by(self, user_id):
        """
        :param user_id: ID of the user to check
        :return: True if this user owns the job
        """
        return self.user_id == user_id

### EOF
