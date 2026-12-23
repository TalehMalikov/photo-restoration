# test_initiate_thaw.py
#
# Unit tests for InitiateThaw
#
# Author: Taleh Malikov
##

from shared_kernel.job_id import JobId
from shared_kernel.user_id import UserId
from services.data_lifecycle.application.initiate_thaw import InitiateThaw
from services.data_lifecycle.domain.archived_result import ArchivedResult
from services.data_lifecycle.domain.value_objects import ArchivedResultStatus, RetrievalTier
from services.data_lifecycle.tests.fakes import FakeArchiveRepository, FakeColdStorage


def make_archived(user_id, archive_id="archive-1"):
    """Builds an ARCHIVED result owned by the given user, for test setup."""
    return ArchivedResult.archive(
        job_id=JobId.new(), user_id=user_id, s3_key_result_file="key", glacier_archive_id=archive_id
    )


def test_thaws_with_expedited_when_available():
    """When Expedited retrieval succeeds, the result moves to THAWING with the Expedited tier recorded."""
    owner = UserId.from_string("user-1")
    repo = FakeArchiveRepository()
    result = make_archived(owner)
    repo.save(result)

    use_case = InitiateThaw(archive_repository=repo, cold_storage=FakeColdStorage(), vault_name="photo-vault", restore_sns_topic="arn:restore")
    error = use_case.execute(owner)

    assert error is None
    updated = repo.records[result.job_id.value]
    assert updated.status == ArchivedResultStatus.THAWING
    assert updated.retrieval_tier == RetrievalTier.EXPEDITED


def test_falls_back_to_standard_when_expedited_unavailable():
    """When Expedited retrieval fails, InitiateThaw retries with Standard."""
    owner = UserId.from_string("user-1")
    repo = FakeArchiveRepository()
    result = make_archived(owner)
    repo.save(result)

    cold_storage = FakeColdStorage()
    cold_storage.fail_tiers = {RetrievalTier.EXPEDITED}

    use_case = InitiateThaw(archive_repository=repo, cold_storage=cold_storage, vault_name="photo-vault", restore_sns_topic="arn:restore")
    error = use_case.execute(owner)

    assert error is None
    updated = repo.records[result.job_id.value]
    assert updated.status == ArchivedResultStatus.THAWING
    assert updated.retrieval_tier == RetrievalTier.STANDARD


def test_skips_results_that_are_already_thawing():
    """A result that's already THAWING is left untouched, not re-thawed."""
    owner = UserId.from_string("user-1")
    repo = FakeArchiveRepository()
    result = make_archived(owner)
    result.begin_thaw(glacier_job_id="retrieval-1", tier=RetrievalTier.EXPEDITED)
    repo.save(result)

    cold_storage = FakeColdStorage()
    use_case = InitiateThaw(archive_repository=repo, cold_storage=cold_storage, vault_name="photo-vault", restore_sns_topic="arn:restore")
    error = use_case.execute(owner)

    assert error is None
    assert len(cold_storage.retrievals) == 0


def test_continues_when_one_result_fails_both_tiers():
    """If both tiers fail for one result, the batch still completes without raising."""
    owner = UserId.from_string("user-1")
    repo = FakeArchiveRepository()
    result = make_archived(owner)
    repo.save(result)

    cold_storage = FakeColdStorage()
    cold_storage.fail_tiers = {RetrievalTier.EXPEDITED, RetrievalTier.STANDARD}

    use_case = InitiateThaw(archive_repository=repo, cold_storage=cold_storage, vault_name="photo-vault", restore_sns_topic="arn:restore")
    error = use_case.execute(owner)

    assert error is None
    assert repo.records[result.job_id.value].status == ArchivedResultStatus.ARCHIVED

### EOF
