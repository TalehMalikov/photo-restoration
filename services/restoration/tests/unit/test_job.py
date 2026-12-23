# test_job.py
#
# Unit tests for the Job aggregate
#
# Author: Taleh Malikov
##

from datetime import datetime

import pytest

from shared_kernel.job_id import JobId
from shared_kernel.user_id import UserId
from services.restoration.domain.job import Job, InvalidJobTransitionError
from services.restoration.domain.value_objects import InputFile, JobStatus


def make_job(user_id=None):
    """Builds a fresh PENDING job to use as a starting point in tests."""
    return Job.submit(
        job_id=JobId.new(),
        user_id=user_id or UserId.from_string("user-1"),
        input_file=InputFile("sample.jpg", 1000, "photo-inputs", "key"),
        submit_time=datetime.now(),
    )


def test_submit_creates_job_in_pending_status():
    """A newly submitted job starts out PENDING."""
    job = make_job()
    assert job.status == JobStatus.PENDING


def test_start_moves_pending_job_to_running():
    """start() moves a PENDING job to RUNNING."""
    job = make_job()
    job.start()
    assert job.status == JobStatus.RUNNING


def test_start_raises_if_job_not_pending():
    """start() refuses to run on a job that's already RUNNING."""
    job = make_job()
    job.start()
    with pytest.raises(InvalidJobTransitionError):
        job.start()


def test_complete_moves_running_job_to_completed():
    """complete() moves a RUNNING job to COMPLETED and records file locations."""
    job = make_job()
    job.start()
    job.complete(s3_key_result_file="result.jpg", s3_key_log_file="log.txt", complete_time=datetime.now())
    assert job.status == JobStatus.COMPLETED
    assert job.s3_key_result_file == "result.jpg"
    assert job.s3_key_log_file == "log.txt"


def test_complete_raises_if_job_not_running():
    """complete() refuses to run on a job that hasn't started."""
    job = make_job()
    with pytest.raises(InvalidJobTransitionError):
        job.complete(s3_key_result_file="result.jpg", s3_key_log_file="log.txt", complete_time=datetime.now())


def test_fail_moves_running_job_to_failed():
    """fail() moves a RUNNING job to FAILED."""
    job = make_job()
    job.start()
    job.fail()
    assert job.status == JobStatus.FAILED


def test_fail_raises_if_job_not_running():
    """fail() refuses to run on a job that hasn't started."""
    job = make_job()
    with pytest.raises(InvalidJobTransitionError):
        job.fail()


def test_is_owned_by_true_for_owner():
    """is_owned_by() confirms the submitting user owns the job."""
    owner = UserId.from_string("user-1")
    job = make_job(user_id=owner)
    assert job.is_owned_by(owner) is True


def test_is_owned_by_false_for_other_user():
    """is_owned_by() rejects a user who didn't submit the job."""
    job = make_job(user_id=UserId.from_string("user-1"))
    assert job.is_owned_by(UserId.from_string("user-2")) is False

### EOF
