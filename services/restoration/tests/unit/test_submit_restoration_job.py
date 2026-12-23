# test_submit_restoration_job.py
#
# Unit tests for RequestUploadUrl and SubmitRestorationJob
#
# Author: Taleh Malikov
##

from datetime import datetime

from shared_kernel.job_id import JobId
from shared_kernel.user_id import UserId
from services.restoration.application.submit_restoration_job import RequestUploadUrl, SubmitRestorationJob
from services.restoration.domain.value_objects import InputFile, JobSizePolicy, UserRole
from services.restoration.tests.fakes import FakeFileStorage, FakeJobEventPublisher, FakeJobRepository


def test_request_upload_url_returns_policy_and_job_id():
    """RequestUploadUrl returns a presigned upload policy and a new job ID."""
    use_case = RequestUploadUrl(file_storage=FakeFileStorage(), inputs_bucket="photo-inputs", upload_expires_in=300)
    error, result = use_case.execute(user_id=UserId.from_string("user-1"), file_name="sample.jpg")
    assert error is None
    upload_policy, job_id = result
    assert "url" in upload_policy
    assert job_id is not None


def test_submit_restoration_job_saves_and_publishes():
    """A valid submission is saved to the repository and published for processing."""
    job_repository = FakeJobRepository()
    event_publisher = FakeJobEventPublisher()
    size_policy = JobSizePolicy(free_tier_max_bytes=1_000_000)
    use_case = SubmitRestorationJob(job_repository=job_repository, event_publisher=event_publisher, size_policy=size_policy)

    error = use_case.execute(
        job_id=JobId.new(),
        user_id=UserId.from_string("user-1"),
        user_role=UserRole.FREE,
        input_file=InputFile("sample.jpg", 1000, "photo-inputs", "key"),
        submit_time=datetime.now(),
    )

    assert error is None
    assert len(job_repository.jobs) == 1
    assert len(event_publisher.published) == 1


def test_submit_restoration_job_rejects_oversized_free_user_job():
    """A free user's oversized job is rejected before it's ever saved or published."""
    job_repository = FakeJobRepository()
    event_publisher = FakeJobEventPublisher()
    size_policy = JobSizePolicy(free_tier_max_bytes=1000)
    use_case = SubmitRestorationJob(job_repository=job_repository, event_publisher=event_publisher, size_policy=size_policy)

    error = use_case.execute(
        job_id=JobId.new(),
        user_id=UserId.from_string("user-1"),
        user_role=UserRole.FREE,
        input_file=InputFile("sample.jpg", 999999, "photo-inputs", "key"),
        submit_time=datetime.now(),
    )

    assert error is not None
    assert len(job_repository.jobs) == 0
    assert len(event_publisher.published) == 0


def test_submit_restoration_job_allows_oversized_premium_user_job():
    """A premium user's oversized job is still accepted."""
    job_repository = FakeJobRepository()
    event_publisher = FakeJobEventPublisher()
    size_policy = JobSizePolicy(free_tier_max_bytes=1000)
    use_case = SubmitRestorationJob(job_repository=job_repository, event_publisher=event_publisher, size_policy=size_policy)

    error = use_case.execute(
        job_id=JobId.new(),
        user_id=UserId.from_string("user-1"),
        user_role=UserRole.PREMIUM,
        input_file=InputFile("sample.jpg", 999999, "photo-inputs", "key"),
        submit_time=datetime.now(),
    )

    assert error is None
    assert len(job_repository.jobs) == 1

### EOF
