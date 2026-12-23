# restore_from_glacier.py
#
# RestoreFromGlacier use case
#
# Author: Taleh Malikov
##


class RestoreFromGlacier:
    """
    Finishes a thaw once Glacier's retrieval job completes: pulls the
    retrieved bytes, puts them back in S3, deletes the Glacier archive,
    and removes the archive record.
    """

    def __init__(self, archive_repository, cold_storage, file_storage, archive_bucket, results_bucket):
        """
        :param archive_repository: port used to fetch and delete the archive record
        :param cold_storage: port used to read the retrieved bytes and delete the archive
        :param file_storage: port used to write the restored file back to S3
        :param archive_bucket: bucket archives are kept in
        :param results_bucket: S3 bucket to restore the file into
        """
        self.archive_repository = archive_repository
        self.cold_storage = cold_storage
        self.file_storage = file_storage
        self.archive_bucket = archive_bucket
        self.results_bucket = results_bucket

    def execute(self, job_id):
        """
        Order matters here: restore to S3, then delete from Glacier, then
        delete the archive record. If a later step fails, the file is never
        lost - worst case it briefly exists in two places, or the archive
        record lingers a bit longer than it should.
        :param job_id: ID of the job whose result is being restored
        :return: error message on failure, or None on success
        """
        error, archived_result = self.archive_repository.get_by_job_id(job_id)
        if error:
            return error
        if archived_result is None:
            # Already restored: events can be delivered more than once.
            return None

        error, data = self.cold_storage.read_retrieved(
            archive_bucket=self.archive_bucket, archive_id=archived_result.glacier_archive_id
        )
        if error:
            return error

        error = self.file_storage.write_bytes(
            bucket=self.results_bucket, key=archived_result.s3_key_result_file, data=data
        )
        if error:
            return error

        error = self.cold_storage.delete_archive(
            archive_bucket=self.archive_bucket, archive_id=archived_result.glacier_archive_id
        )
        if error:
            return error

        return self.archive_repository.delete(job_id)

### EOF
