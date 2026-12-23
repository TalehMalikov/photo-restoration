# test_archived_result.py
#
# Unit tests for the ArchivedResult aggregate
#
# Author: Taleh Malikov
##

import pytest

from shared_kernel.job_id import JobId
from shared_kernel.user_id import UserId
from services.data_lifecycle.domain.archived_result import ArchivedResult, InvalidArchiveTransitionError
from services.data_lifecycle.domain.value_objects import ArchivedResultStatus, RetrievalTier


def make_archived_result():
    """Builds a fresh ArchivedResult in ARCHIVED status to use as a test starting point."""
    return ArchivedResult.archive(
        job_id=JobId.new(),
        user_id=UserId.from_string("user-1"),
        s3_key_result_file="user-1/job-1/result.jpg",
        glacier_archive_id="archive-1",
    )


def test_archive_creates_result_in_archived_status():
    """A newly archived result starts out ARCHIVED, with no thaw info set."""
    result = make_archived_result()
    assert result.status == ArchivedResultStatus.ARCHIVED
    assert result.glacier_job_id is None
    assert result.retrieval_tier is None


def test_begin_thaw_moves_archived_to_thawing():
    """begin_thaw() moves an ARCHIVED result to THAWING and records the retrieval details."""
    result = make_archived_result()
    result.begin_thaw(glacier_job_id="retrieval-1", tier=RetrievalTier.EXPEDITED)
    assert result.status == ArchivedResultStatus.THAWING
    assert result.glacier_job_id == "retrieval-1"
    assert result.retrieval_tier == RetrievalTier.EXPEDITED


def test_begin_thaw_raises_if_not_archived():
    """begin_thaw() refuses to run on a result that's already thawing."""
    result = make_archived_result()
    result.begin_thaw(glacier_job_id="retrieval-1", tier=RetrievalTier.EXPEDITED)
    with pytest.raises(InvalidArchiveTransitionError):
        result.begin_thaw(glacier_job_id="retrieval-2", tier=RetrievalTier.STANDARD)

### EOF
