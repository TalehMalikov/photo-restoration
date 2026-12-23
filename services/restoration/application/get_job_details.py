# get_job_details.py
#
# ListJobsForUser / GetJobDetails / GetJobLog use cases
#
# Author: Taleh Malikov
##


class ListJobsForUser:
    """Lists all jobs belonging to a user."""

    def __init__(self, job_repository):
        """
        :param job_repository: port used to fetch jobs
        """
        self.job_repository = job_repository

    def execute(self, user_id):
        """
        :param user_id: ID of the user whose jobs to list
        :return: error message on failure, or a list of job summary dicts on success
        """
        error, jobs = self.job_repository.list_by_user(user_id)
        if error:
            return error, None

        summaries = [
            {
                "job_id": job.job_id.value,
                "input_file_name": job.input_file.file_name,
                "submit_time": job.submit_time.isoformat(),
                "status": job.status.value,
            }
            for job in jobs
        ]
        return None, summaries


class GetJobDetails:
    """Fetches full details of a single job, including download links."""

    def __init__(self, job_repository, file_storage, download_expires_in, results_bucket):
        """
        :param job_repository: port used to fetch the job
        :param file_storage: port used to generate presigned download URLs
        :param download_expires_in: seconds until presigned download URLs expire
        :param results_bucket: S3 bucket result files are stored in
        """
        self.job_repository = job_repository
        self.file_storage = file_storage
        self.download_expires_in = download_expires_in
        self.results_bucket = results_bucket

    def execute(self, job_id, requesting_user_id):
        """
        :param job_id: ID of the job to fetch
        :param requesting_user_id: ID of the user making the request
        :return: error message on failure (not found / not authorized), or a job details dict on success
        """
        error, job = self.job_repository.get_by_id(job_id)
        if error:
            return error, None
        if job is None:
            return "job not found", None
        if not job.is_owned_by(requesting_user_id):
            return "not authorized", None

        error, input_url = self.file_storage.generate_download_url(
            bucket=job.input_file.s3_bucket, key=job.input_file.s3_key, expires_in=self.download_expires_in
        )
        if error:
            return error, None

        # A completed job whose result has left S3 was moved to cold storage by Data Lifecycle.
        result_url = None
        in_storage = False
        if job.s3_key_result_file:
            error, in_storage = self.file_storage.exists(bucket=self.results_bucket, key=job.s3_key_result_file)
            if error:
                return error, None
        if in_storage:
            error, result_url = self.file_storage.generate_download_url(
                bucket=self.results_bucket, key=job.s3_key_result_file, expires_in=self.download_expires_in
            )
            if error:
                return error, None

        details = {
            "job_id": job.job_id.value,
            "input_file_name": job.input_file.file_name,
            "submit_time": job.submit_time.isoformat(),
            "complete_time": job.complete_time.isoformat() if job.complete_time else None,
            "status": job.status.value,
            "input_url": input_url,
            "result_url": result_url,
            "result_archived": bool(job.s3_key_result_file) and not in_storage,
        }
        return None, details


class GetJobLog:
    """Fetches the log file contents for a completed job."""

    def __init__(self, job_repository, file_storage, results_bucket):
        """
        :param job_repository: port used to fetch the job
        :param file_storage: port used to read the log file
        :param results_bucket: S3 bucket log files are stored in
        """
        self.job_repository = job_repository
        self.file_storage = file_storage
        self.results_bucket = results_bucket

    def execute(self, job_id, requesting_user_id):
        """
        :param job_id: ID of the job whose log to fetch
        :param requesting_user_id: ID of the user making the request
        :return: error message on failure (not found / not authorized), or the log text on success
        """
        error, job = self.job_repository.get_by_id(job_id)
        if error:
            return error, None
        if job is None:
            return "job not found", None
        if not job.is_owned_by(requesting_user_id):
            return "not authorized", None
        if not job.s3_key_log_file:
            return "log not available yet", None

        error, log_text = self.file_storage.read_text(bucket=self.results_bucket, key=job.s3_key_log_file)
        if error:
            return error, None

        return None, log_text

### EOF
