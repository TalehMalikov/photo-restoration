# fakes.py
#
# In-memory fakes for Data Lifecycle's outbound ports, used by unit tests
#
# Author: Taleh Malikov
##


class FakeArchiveRepository:
    """In-memory stand-in for ArchiveRepository."""

    def __init__(self):
        self.records = {}

    def save(self, archived_result):
        self.records[archived_result.job_id.value] = archived_result
        return None

    def get_by_job_id(self, job_id):
        return None, self.records.get(job_id.value)

    def list_by_user(self, user_id):
        return None, [r for r in self.records.values() if r.user_id.value == user_id.value]

    def update(self, archived_result):
        self.records[archived_result.job_id.value] = archived_result
        return None

    def delete(self, job_id):
        self.records.pop(job_id.value, None)
        return None


class FakeColdStorage:
    """
    In-memory stand-in for ColdStorage. Set `fail_tiers = {RetrievalTier.EXPEDITED}`
    before a test to simulate Glacier refusing a given tier (e.g. InsufficientCapacityException).
    """

    def __init__(self):
        self.archives = {}
        self.retrieved = set()
        self.fail_tiers = set()

    def archive(self, archive_bucket, archive_id, data):
        self.archives[archive_id] = data
        return None

    def begin_retrieval(self, archive_bucket, archive_id, tier):
        if tier in self.fail_tiers:
            return f"{tier.value} retrieval unavailable"
        self.retrieved.add(archive_id)
        return None

    def read_retrieved(self, archive_bucket, archive_id):
        if archive_id not in self.retrieved:
            return f"not retrieved: {archive_id}", None
        return None, self.archives[archive_id]

    def delete_archive(self, archive_bucket, archive_id):
        self.archives.pop(archive_id, None)
        return None


class FakeFileStorage:
    """In-memory stand-in for Data Lifecycle's (bytes-based) FileStorage port."""

    def __init__(self):
        self.objects = {}
        self.deleted = []

    def read_bytes(self, bucket, key):
        data = self.objects.get((bucket, key))
        if data is None:
            return f"not found: {key}", None
        return None, data

    def write_bytes(self, bucket, key, data):
        self.objects[(bucket, key)] = data
        return None

    def delete_object(self, bucket, key):
        self.deleted.append((bucket, key))
        self.objects.pop((bucket, key), None)
        return None

### EOF
