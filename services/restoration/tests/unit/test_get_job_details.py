# test_get_job_details.py
#
# Unit tests for ListJobsForUser, GetJobDetails, GetJobLog
#
# Author: Taleh Malikov
##

from datetime import datetime

from shared_kernel.job_id import JobId
from shared_kernel.user_id import UserId
from services.restoration.application.get_job_details import GetJobDetails, GetJobLog, ListJobsForUser
from services.restoration.domain.job import Job
from services.restoration.domain.value_objects import InputFile
from services.restoration.tests.fakes import FakeFileStorage, FakeJobRepository


def make_completed_job(owner_id):
    """Builds a COMPLETED job owned by the given user, for use in test setup."""
    job = Job.submit(
        job_id=JobId.new(),
        user_id=owner_id,
        input_file=InputFile("sample.jpg", 1000, "photo-inputs", "key"),
        submit_time=datetime.now(),
    )
    job.start()
    job.complete(s3_key_result_file="result.jpg", s3_key_log_file="log.txt", complete_time=datetime.now())
    return job


def test_list_jobs_for_user_returns_only_that_users_jobs():
    """ListJobsForUser only returns jobs belonging to the requested user."""
    repo = FakeJobRepository()
    owner = UserId.from_string("user-1")
    other = UserId.from_string("user-2")
    repo.save(make_completed_job(owner))
    repo.save(make_completed_job(other))

    use_case = ListJobsForUser(job_repository=repo)
    error, summaries = use_case.execute(owner)

    assert error is None
    assert len(summaries) == 1


def test_get_job_details_returns_error_when_not_found():
    """GetJobDetails returns an error if the job doesn't exist."""
    use_case = GetJobDetails(job_repository=FakeJobRepository(), file_storage=FakeFileStorage(), download_expires_in=300, results_bucket="photo-results")
    error, details = use_case.execute(job_id=JobId.new(), requesting_user_id=UserId.from_string("user-1"))
    assert error is not None
    assert details is None


def test_get_job_details_returns_error_when_not_owner():
    """GetJobDetails refuses to return details to a user who doesn't own the job."""
    repo = FakeJobRepository()
    owner = UserId.from_string("user-1")
    job = make_completed_job(owner)
    repo.save(job)

    use_case = GetJobDetails(job_repository=repo, file_storage=FakeFileStorage(), download_expires_in=300, results_bucket="photo-results")
    error, details = use_case.execute(job_id=job.job_id, requesting_user_id=UserId.from_string("user-2"))

    assert error is not None
    assert details is None


def test_get_job_details_returns_details_for_owner():
    """GetJobDetails returns full details, including a download URL, to the owner."""
    repo = FakeJobRepository()
    owner = UserId.from_string("user-1")
    job = make_completed_job(owner)
    repo.save(job)

    use_case = GetJobDetails(job_repository=repo, file_storage=FakeFileStorage(), download_expires_in=300, results_bucket="photo-results")
    error, details = use_case.execute(job_id=job.job_id, requesting_user_id=owner)

    assert error is None
    assert details is not None


def test_get_job_log_returns_error_when_not_owner():
    """GetJobLog refuses to return a log to a user who doesn't own the job."""
    repo = FakeJobRepository()
    owner = UserId.from_string("user-1")
    job = make_completed_job(owner)
    repo.save(job)

    use_case = GetJobLog(job_repository=repo, file_storage=FakeFileStorage(), results_bucket="photo-results")
    error, log_text = use_case.execute(job_id=job.job_id, requesting_user_id=UserId.from_string("user-2"))

    assert error is not None
    assert log_text is None


def test_get_job_log_returns_text_for_owner():
    """GetJobLog returns the log file's contents to the owner."""
    repo = FakeJobRepository()
    file_storage = FakeFileStorage()
    owner = UserId.from_string("user-1")
    job = make_completed_job(owner)
    repo.save(job)
    file_storage.texts["log.txt"] = "restoration log contents"

    use_case = GetJobLog(job_repository=repo, file_storage=file_storage, results_bucket="photo-results")
    error, log_text = use_case.execute(job_id=job.job_id, requesting_user_id=owner)

    assert error is None
    assert log_text == "restoration log contents"

### EOF
