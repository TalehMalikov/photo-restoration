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
    cold_storage.archives["archive-1"] = b"restored data"
    cold_storage.retrieved.add("archive-1")
    file_storage = FakeFileStorage()

    use_case = RestoreFromGlacier(
        archive_repository=repo, cold_storage=cold_storage, file_storage=file_storage, archive_bucket="photo-archive", results_bucket="photo-results"
    )
    error = use_case.execute(job_id=job_id)

    assert error is None
    assert file_storage.objects[("photo-results", "key")] == b"restored data"
    assert cold_storage.archives == {}
    assert job_id.value not in repo.records


def test_repeated_event_after_restore_is_harmless():
    """Events can arrive twice: with no archive record left, there is nothing to do."""
    use_case = RestoreFromGlacier(
        archive_repository=FakeArchiveRepository(),
        cold_storage=FakeColdStorage(),
        file_storage=FakeFileStorage(),
        archive_bucket="photo-archive",
        results_bucket="photo-results",
    )
    error = use_case.execute(job_id=JobId.new())
    assert error is None

### EOF
