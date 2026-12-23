# archived_result.py
#
# ArchivedResult aggregate: archive/thaw/restore state and retrieval-tier rules
#
# Author: Taleh Malikov
##

from dataclasses import dataclass

from shared_kernel.errors import DomainError
from shared_kernel.job_id import JobId
from shared_kernel.user_id import UserId
from services.data_lifecycle.domain.value_objects import ArchivedResultStatus, RetrievalTier


class InvalidArchiveTransitionError(DomainError):
    """Raised when an ArchivedResult status change isn't allowed from its current state."""


@dataclass
class ArchivedResult:
    """
    Tracks a job's result file once it's been moved to Glacier. References
    the Job by ID rather than embedding it - this aggregate belongs to Data
    Lifecycle, not Restoration, even though both ultimately relate to the
    same underlying job.
    """

    job_id: JobId
    user_id: UserId
    s3_key_result_file: str
    glacier_archive_id: str
    status: ArchivedResultStatus
    glacier_job_id: str | None = None
    retrieval_tier: RetrievalTier | None = None

    @staticmethod
    def archive(job_id, user_id, s3_key_result_file, glacier_archive_id):
        """
        Creates a new ArchivedResult in ARCHIVED status, right after a
        result file has been moved to Glacier.
        :param job_id: ID of the job whose result was archived
        :param user_id: ID of the job's owner
        :param s3_key_result_file: S3 key the file lived at before archiving (needed to restore it later)
        :param glacier_archive_id: ID Glacier assigned to the archived object
        :return: a new ArchivedResult in ARCHIVED status
        """
        return ArchivedResult(
            job_id=job_id,
            user_id=user_id,
            s3_key_result_file=s3_key_result_file,
            glacier_archive_id=glacier_archive_id,
            status=ArchivedResultStatus.ARCHIVED,
        )

    def begin_thaw(self, glacier_job_id, tier):
        """
        Moves the result from ARCHIVED to THAWING, recording which Glacier
        retrieval job and tier were used.
        :param glacier_job_id: ID Glacier assigned to the retrieval job
        :param tier: RetrievalTier used for this attempt
        :raises InvalidArchiveTransitionError: if not currently ARCHIVED
        """
        if self.status != ArchivedResultStatus.ARCHIVED:
            raise InvalidArchiveTransitionError(f"cannot begin thaw on result in {self.status} status")
        self.status = ArchivedResultStatus.THAWING
        self.glacier_job_id = glacier_job_id
        self.retrieval_tier = tier

### EOF
