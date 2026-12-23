# fakes.py
#
# In-memory fakes for Restoration's outbound ports, used by unit tests
#
# Author: Taleh Malikov
##

import copy


class FakeJobRepository:
    """
    In-memory stand-in for JobRepository. Deep-copies on the way in and out
    so that mutating a Job returned by get_by_id doesn't silently mutate
    what's "stored" too - a real repository round-trips through
    serialization and could never alias like that, and the optimistic
    concurrency check in update() only means anything if it doesn't.
    """

    def __init__(self):
        self.jobs = {}

    def save(self, job):
        """
        :param job: the Job to save
        :return: None (fake never fails)
        """
        self.jobs[job.job_id.value] = copy.deepcopy(job)
        return None

    def get_by_id(self, job_id):
        """
        :param job_id: ID of the job to fetch
        :return: (None, Job or None)
        """
        job = self.jobs.get(job_id.value)
        return None, (copy.deepcopy(job) if job else None)

    def list_by_user(self, user_id):
        """
        :param user_id: ID of the user whose jobs to list
        :return: (None, list of Jobs)
        """
        return None, [copy.deepcopy(job) for job in self.jobs.values() if job.user_id.value == user_id.value]

    def update(self, job, expected_status):
        """
        :param job: the Job with updated fields
        :param expected_status: status the job is expected to currently have in storage
        :return: error message if the stored status doesn't match, otherwise None
        """
        stored = self.jobs.get(job.job_id.value)
        if stored is None or stored.status != expected_status:
            return "status mismatch"
        self.jobs[job.job_id.value] = copy.deepcopy(job)
        return None


class FakeFileStorage:
    """In-memory stand-in for FileStorage. Pre-load `texts[key]` for read_text tests."""

    def __init__(self):
        self.texts = {}
        self.objects = {}
        self.missing = set()

    def generate_upload_url(self, bucket, key, expires_in):
        """
        :return: (None, fake presigned POST dict)
        """
        return None, {"url": f"https://{bucket}.s3.amazonaws.com", "fields": {"key": key}}

    def generate_download_url(self, bucket, key, expires_in):
        """
        :return: (None, fake presigned URL string)
        """
        return None, f"https://{bucket}.s3.amazonaws.com/{key}"

    def exists(self, bucket, key):
        """
        :return: (None, False) for keys in self.missing, otherwise (None, True)
        """
        return None, key not in self.missing

    def read_text(self, bucket, key):
        """
        :return: (None, text) if key was pre-loaded into self.texts, otherwise (error, None)
        """
        if key not in self.texts:
            return f"not found: {key}", None
        return None, self.texts[key]

    def read_bytes(self, bucket, key):
        """
        :return: (None, bytes) if key is in self.objects, otherwise (error, None)
        """
        if key not in self.objects:
            return f"not found: {key}", None
        return None, self.objects[key]

    def write_bytes(self, bucket, key, data, content_type):
        """
        :return: None (fake never fails; stores data in self.objects for inspection)
        """
        self.objects[key] = data
        return None

    def write_text(self, bucket, key, content):
        """
        :return: None (fake never fails; stores content in self.texts for inspection)
        """
        self.texts[key] = content
        return None


class FakeJobEventPublisher:
    """In-memory stand-in for JobEventPublisher. Records everything published."""

    def __init__(self):
        self.published = []
        self.completed = []

    def publish_job_submitted(self, job):
        """
        :param job: the newly submitted Job
        :return: None (fake never fails)
        """
        self.published.append(job)
        return None

    def publish_job_completed(self, job):
        """
        :param job: the completed Job
        :return: None (fake never fails)
        """
        self.completed.append(job)
        return None


class FakeArchiveScheduler:
    """In-memory stand-in for ArchiveScheduler. Records every schedule requested."""

    def __init__(self):
        self.scheduled = []

    def schedule_archive_check(self, job_id, user_id, results_bucket, s3_key_result_file, delay_seconds):
        """
        :return: None (fake never fails)
        """
        self.scheduled.append(
            {
                "job_id": job_id,
                "user_id": user_id,
                "results_bucket": results_bucket,
                "s3_key_result_file": s3_key_result_file,
                "delay_seconds": delay_seconds,
            }
        )
        return None

### EOF
