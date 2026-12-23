# test_restoration_worker.py
#
# Unit tests for RestorationWorker - specifically that a successful run
# publishes JobCompleted and schedules the archive check (closing the two
# gaps flagged in docs/architecture/adr-003 and infra/README.md)
#
# Author: Taleh Malikov
##

import json
import subprocess
from datetime import datetime, timezone
from unittest.mock import Mock, patch

import pytest

from services.restoration.domain.job import Job
from services.restoration.domain.value_objects import InputFile, JobStatus
from services.restoration.presentation.worker.restoration_worker import MAX_ATTEMPTS, RestorationWorker
from services.restoration.tests.fakes import FakeArchiveScheduler, FakeFileStorage, FakeJobEventPublisher, FakeJobRepository
from shared_kernel.job_id import JobId
from shared_kernel.user_id import UserId

# Deliberately not valid UTF-8: photos must survive the pipeline as raw bytes.
RESTORED = b"\xff\xd8\xff\x00restored"


def _build_worker(tmp_path, job_repository, file_storage, event_publisher, archive_scheduler):
    return RestorationWorker(
        sqs=None,
        job_repository=job_repository,
        file_storage=file_storage,
        event_publisher=event_publisher,
        archive_scheduler=archive_scheduler,
        queue_url="queue-url",
        results_bucket="results-bucket",
        jobs_dir=str(tmp_path),
        restorer_command="true",
        archive_delay_seconds=180,
    )


def _restorer_run(*args, **kwargs):
    """Stands in for subprocess.run: writes a log and a result file where the worker expects them."""
    kwargs["stdout"].write("restoration log\n")
    input_path = args[0][-1]
    with open(f"{input_path}.restored.jpg", "wb") as f:
        f.write(RESTORED)


def test_run_job_publishes_completion_and_schedules_archive_check(tmp_path):
    input_file = InputFile(file_name="input.jpg", size_bytes=10, s3_bucket="inputs-bucket", s3_key="u1/j1/input.jpg")
    job = Job.submit(
        job_id=JobId.new(), user_id=UserId.from_string("u1"), input_file=input_file, submit_time=datetime.now(timezone.utc)
    )

    job_repository = FakeJobRepository()
    job_repository.save(job)

    file_storage = FakeFileStorage()
    file_storage.objects[input_file.s3_key] = b"\xff\xd8\xfforiginal"

    event_publisher = FakeJobEventPublisher()
    archive_scheduler = FakeArchiveScheduler()
    worker = _build_worker(tmp_path, job_repository, file_storage, event_publisher, archive_scheduler)

    with patch("subprocess.run", side_effect=_restorer_run):
        error = worker._run_job({"job_id": job.job_id.value})

    assert error is None
    assert job_repository.jobs[job.job_id.value].status == JobStatus.COMPLETED

    assert file_storage.objects[f"u1/{job.job_id.value}/photo.restored.jpg"] == RESTORED

    assert len(event_publisher.completed) == 1
    assert event_publisher.completed[0].job_id == job.job_id

    assert len(archive_scheduler.scheduled) == 1
    scheduled = archive_scheduler.scheduled[0]
    assert scheduled["job_id"] == job.job_id
    assert scheduled["user_id"] == job.user_id
    assert scheduled["results_bucket"] == "results-bucket"
    assert scheduled["delay_seconds"] == 180


def test_run_job_does_not_notify_or_schedule_on_failure(tmp_path):
    input_file = InputFile(file_name="input.jpg", size_bytes=10, s3_bucket="inputs-bucket", s3_key="u1/j1/input.jpg")
    job = Job.submit(
        job_id=JobId.new(), user_id=UserId.from_string("u1"), input_file=input_file, submit_time=datetime.now(timezone.utc)
    )

    job_repository = FakeJobRepository()
    job_repository.save(job)

    # Input file was never pre-loaded into the fake, so the download step fails.
    file_storage = FakeFileStorage()
    event_publisher = FakeJobEventPublisher()
    archive_scheduler = FakeArchiveScheduler()
    worker = _build_worker(tmp_path, job_repository, file_storage, event_publisher, archive_scheduler)

    error = worker._run_job({"job_id": job.job_id.value})

    assert error is not None
    assert job_repository.jobs[job.job_id.value].status == JobStatus.FAILED
    assert event_publisher.completed == []
    assert archive_scheduler.scheduled == []

### EOF


@pytest.fixture
def queued(tmp_path):
    """A worker with one submitted job, and a way to deliver that job's message."""
    input_file = InputFile(file_name="input.jpg", size_bytes=10, s3_bucket="inputs-bucket", s3_key="u1/j1/input.jpg")
    job = Job.submit(
        job_id=JobId.new(), user_id=UserId.from_string("u1"), input_file=input_file, submit_time=datetime.now(timezone.utc)
    )
    repository = FakeJobRepository()
    repository.save(job)
    file_storage = FakeFileStorage()
    file_storage.objects[input_file.s3_key] = b"\xff\xd8\xfforiginal"
    worker = _build_worker(tmp_path, repository, file_storage, FakeJobEventPublisher(), FakeArchiveScheduler())
    worker.sqs = Mock()

    def deliver(attempt, restorer=_restorer_run):
        worker.sqs.receive_message.return_value = {
            "Messages": [
                {
                    "Body": json.dumps({"job_id": job.job_id.value}),
                    "ReceiptHandle": "receipt",
                    "Attributes": {"ApproximateReceiveCount": str(attempt)},
                }
            ]
        }
        with patch("subprocess.run", side_effect=restorer):
            worker.poll_once()

    return worker, job, deliver


def _status(worker, job):
    return worker.job_repository.jobs[job.job_id.value].status


def test_a_job_is_finished_after_its_worker_died(queued):
    worker, job, deliver = queued
    with pytest.raises(SystemExit):
        deliver(1, restorer=SystemExit)
    assert _status(worker, job) == JobStatus.RUNNING
    worker.sqs.delete_message.assert_not_called()

    deliver(2)

    assert _status(worker, job) == JobStatus.COMPLETED
    assert len(worker.event_publisher.completed) == 1
    worker.sqs.delete_message.assert_called_once()


def test_a_job_that_keeps_killing_workers_ends_as_failed(queued):
    worker, job, deliver = queued
    for attempt in range(1, MAX_ATTEMPTS):
        with pytest.raises(SystemExit):
            deliver(attempt, restorer=SystemExit)

    deliver(MAX_ATTEMPTS)

    assert _status(worker, job) == JobStatus.FAILED
    worker.sqs.delete_message.assert_called_once()


def test_a_duplicate_message_does_not_disturb_a_running_job(queued):
    worker, job, deliver = queued
    worker.job_repository.jobs[job.job_id.value].status = JobStatus.RUNNING

    deliver(1)

    assert _status(worker, job) == JobStatus.RUNNING
    assert worker.event_publisher.completed == []


def test_a_finished_job_is_not_run_again(queued):
    worker, job, deliver = queued
    deliver(1)
    deliver(2)
    assert len(worker.event_publisher.completed) == 1


def test_the_message_stays_queued_when_the_status_cannot_be_saved(queued):
    worker, _, deliver = queued
    with patch.object(worker.job_repository, "update", return_value="dynamodb update error"):
        deliver(1)
    worker.sqs.delete_message.assert_not_called()


def test_a_restorer_that_hangs_fails_the_job(queued):
    worker, job, deliver = queued
    deliver(1, restorer=subprocess.TimeoutExpired("restore", 600))
    assert _status(worker, job) == JobStatus.FAILED
