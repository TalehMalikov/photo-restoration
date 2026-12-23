# test_restore_from_glacier.py
#
# Unit tests for RestoreFromGlacier
#
# Author: Taleh Malikov
##

from shared_kernel.job_id import JobId
from shared_kernel.user_id import UserId
from services.data_lifecycle.application.restore_from_glacier import RestoreFromGlacier
from services.data_lifecycle.domain.archived_result import ArchivedResult
from services.data_lifecycle.tests.fakes import FakeArchiveRepository, FakeColdStorage, FakeFileStorage


def test_restores_file_deletes_archive_and_removes_record():
    """A successful restore writes the file to S3, deletes the Glacier archive, and clears the record."""
    owner = UserId.from_string("user-1")
    job_id = JobId.new()
    result = ArchivedResult.archive(job_id=job_id, user_id=owner, s3_key_result_file="key", glacier_archive_id="archive-1")

    repo = FakeArchiveRepository()
    repo.save(result)
    cold_storage = FakeColdStorage()
    cold_storage.retrievals["retrieval-1"] = b"restored data"
    file_storage = FakeFileStorage()

    use_case = RestoreFromGlacier(
        archive_repository=repo, cold_storage=cold_storage, file_storage=file_storage, vault_name="photo-vault", results_bucket="photo-results"
    )
    error = use_case.execute(job_id=job_id, glacier_job_id="retrieval-1")

    assert error is None
    assert file_storage.objects[("photo-results", "key")] == b"restored data"
    assert "archive-1" in cold_storage.deleted_archives
    assert job_id.value not in repo.records


def test_returns_error_when_no_archive_record_found():
    """If there's no archive record for the job, restore fails cleanly."""
    use_case = RestoreFromGlacier(
        archive_repository=FakeArchiveRepository(),
        cold_storage=FakeColdStorage(),
        file_storage=FakeFileStorage(),
        vault_name="photo-vault",
        results_bucket="photo-results",
    )
    error = use_case.execute(job_id=JobId.new(), glacier_job_id="retrieval-1")
    assert error is not None

### EOF
