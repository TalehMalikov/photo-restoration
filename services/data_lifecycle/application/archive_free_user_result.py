# archive_free_user_result.py
#
# ArchiveFreeUserResult use case
#
# Author: Taleh Malikov
##

from services.data_lifecycle.domain.archived_result import ArchivedResult


class ArchiveFreeUserResult:
    """Moves a free user's result file from S3 to Glacier, once its retention window has passed."""

    def __init__(self, archive_repository, cold_storage, file_storage, archive_bucket):
        """
        :param archive_repository: port used to save the archive record
        :param cold_storage: port used to write the file to Glacier
        :param file_storage: port used to read the file from S3 and delete it after archiving
        :param archive_bucket: bucket archives are kept in
        """
        self.archive_repository = archive_repository
        self.cold_storage = cold_storage
        self.file_storage = file_storage
        self.archive_bucket = archive_bucket

    def execute(self, job_id, user_id, results_bucket, s3_key_result_file):
        """
        :param job_id: ID of the job whose result is being archived
        :param user_id: ID of the job's owner
        :param results_bucket: S3 bucket the result file currently lives in
        :param s3_key_result_file: S3 key of the result file
        :return: error message on failure, or None on success
        """
        error, data = self.file_storage.read_bytes(bucket=results_bucket, key=s3_key_result_file)
        if error:
            return error

        # One archive per job, so the job ID doubles as the archive ID - that's
        # how the restore Lambda knows which job a finished retrieval is for.
        archive_id = job_id.value
        error = self.cold_storage.archive(archive_bucket=self.archive_bucket, archive_id=archive_id, data=data)
        if error:
            return error

        archived_result = ArchivedResult.archive(
            job_id=job_id,
            user_id=user_id,
            s3_key_result_file=s3_key_result_file,
            glacier_archive_id=archive_id,
        )
        error = self.archive_repository.save(archived_result)
        if error:
            return error

        # Archive-then-delete, in that order: if this delete fails, the file
        # just exists in both S3 and Glacier for a while - wasteful but not
        # lossy. Deleting first and archiving second could lose data if the
        # archive step failed.
        return self.file_storage.delete_object(bucket=results_bucket, key=s3_key_result_file)

### EOF
