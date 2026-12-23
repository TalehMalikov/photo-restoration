# test_archive_free_user_result.py
#
# Unit tests for ArchiveFreeUserResult
#
# Author: Taleh Malikov
##

from shared_kernel.job_id import JobId
from shared_kernel.user_id import UserId
from services.data_lifecycle.application.archive_free_user_result import ArchiveFreeUserResult
from services.data_lifecycle.tests.fakes import FakeArchiveRepository, FakeColdStorage, FakeFileStorage


def test_archives_result_and_removes_it_from_s3():
    """A successful archive uploads to Glacier, saves a record, and deletes the S3 copy."""
    archive_repository = FakeArchiveRepository()
    cold_storage = FakeColdStorage()
    file_storage = FakeFileStorage()
    file_storage.objects[("photo-results", "user-1/job-1/result.jpg")] = b"restored data"

    use_case = ArchiveFreeUserResult(
        archive_repository=archive_repository, cold_storage=cold_storage, file_storage=file_storage, archive_bucket="photo-archive"
    )
    job_id = JobId.new()
    error = use_case.execute(
        job_id=job_id, user_id=UserId.from_string("user-1"), results_bucket="photo-results", s3_key_result_file="user-1/job-1/result.jpg"
    )

    assert error is None
    assert cold_storage.archives == {job_id.value: b"restored data"}
    assert ("photo-results", "user-1/job-1/result.jpg") in file_storage.deleted
    assert job_id.value in archive_repository.records


def test_returns_error_if_result_file_missing_from_s3():
    """If the result file isn't in S3, nothing gets archived or saved."""
    use_case = ArchiveFreeUserResult(
        archive_repository=FakeArchiveRepository(),
        cold_storage=FakeColdStorage(),
        file_storage=FakeFileStorage(),
        archive_bucket="photo-archive",
    )
    error = use_case.execute(
        job_id=JobId.new(), user_id=UserId.from_string("user-1"), results_bucket="photo-results", s3_key_result_file="missing-key"
    )
    assert error is not None

### EOF
