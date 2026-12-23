# initiate_thaw.py
#
# InitiateThaw use case (Expedited-first, Standard-fallback retrieval)
#
# Author: Taleh Malikov
##

from services.data_lifecycle.domain.value_objects import ArchivedResultStatus, RetrievalTier


class InitiateThaw:
    """
    Starts Glacier retrieval for all of a user's archived results, e.g. right
    after they upgrade to Premium. Tries Expedited retrieval first (minutes),
    falling back to Standard (hours) if Glacier can't serve Expedited right now.
    """

    def __init__(self, archive_repository, cold_storage, archive_bucket):
        """
        :param archive_repository: port used to fetch and update archive records
        :param cold_storage: port used to start Glacier retrieval jobs
        :param archive_bucket: bucket archives are kept in
        """
        self.archive_repository = archive_repository
        self.cold_storage = cold_storage
        self.archive_bucket = archive_bucket

    def execute(self, user_id):
        """
        Thaws every ARCHIVED result belonging to the user. Individual
        failures are skipped rather than aborting the whole batch - one
        bad archive shouldn't block the rest of the user's files.
        :param user_id: ID of the user whose archived results to thaw
        :return: error message if the archive list itself couldn't be fetched, otherwise None
        """
        error, archived_results = self.archive_repository.list_by_user(user_id)
        if error:
            return error

        for archived_result in archived_results:
            if archived_result.status == ArchivedResultStatus.ARCHIVED:
                self._thaw_one(archived_result)

        return None

    def _thaw_one(self, archived_result):
        """
        Attempts Expedited retrieval, falls back to Standard on failure.
        :param archived_result: the ArchivedResult to thaw
        :return: error message if both tiers failed, otherwise None
        """
        for tier in (RetrievalTier.EXPEDITED, RetrievalTier.STANDARD):
            error = self.cold_storage.begin_retrieval(
                archive_bucket=self.archive_bucket, archive_id=archived_result.glacier_archive_id, tier=tier
            )
            if not error:
                break

        if error:
            return error

        archived_result.begin_thaw(tier=tier)
        return self.archive_repository.update(archived_result)

### EOF
