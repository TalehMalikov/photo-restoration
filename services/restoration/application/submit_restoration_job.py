# submit_restoration_job.py
#
# RequestUploadUrl / SubmitRestorationJob use cases
#
# Author: Taleh Malikov
##

from shared_kernel.job_id import JobId
from services.restoration.domain.job import Job
from services.restoration.domain.value_objects import JobTooLargeError


class RequestUploadUrl:
    """Generates a presigned S3 upload policy for a new job submission."""

    def __init__(self, file_storage, inputs_bucket, upload_expires_in):
        """
        :param file_storage: port used to generate the presigned upload policy
        :param inputs_bucket: S3 bucket input files get uploaded to
        :param upload_expires_in: seconds until the presigned POST expires
        """
        self.file_storage = file_storage
        self.inputs_bucket = inputs_bucket
        self.upload_expires_in = upload_expires_in

    def execute(self, user_id, file_name):
        """
        :param user_id: ID of the submitting user
        :param file_name: name of the file being uploaded
        :return: error message on failure, or (upload policy dict, job_id) on success
        """
        job_id = JobId.new()
        key = f"{user_id.value}/{job_id.value}~{file_name}"

        error, upload_policy = self.file_storage.generate_upload_url(
            bucket=self.inputs_bucket, key=key, expires_in=self.upload_expires_in
        )
        if error:
            return error, None

        return None, (upload_policy, job_id)


class SubmitRestorationJob:
    """Creates a job for a file already uploaded to S3, and publishes it for processing."""

    def __init__(self, job_repository, event_publisher, size_policy):
        """
        :param job_repository: port used to save the new job
        :param event_publisher: port used to announce the submission
        :param size_policy: enforces the free-tier size limit
        """
        self.job_repository = job_repository
        self.event_publisher = event_publisher
        self.size_policy = size_policy

    def execute(self, job_id, user_id, user_role, input_file, submit_time):
        """
        :param job_id: pre-generated ID for this job
        :param user_id: ID of the submitting user
        :param user_role: role of the submitting user (free_user / premium_user)
        :param input_file: metadata of the file already uploaded to S3
        :param submit_time: when the job was submitted
        :return: error message on failure (including job-too-large), or None on success
        """
        try:
            self.size_policy.ensure_allowed(size_bytes=input_file.size_bytes, role=user_role)
        except JobTooLargeError as e:
            return str(e)

        job = Job.submit(job_id=job_id, user_id=user_id, input_file=input_file, submit_time=submit_time)

        error = self.job_repository.save(job)
        if error:
            return error

        error = self.event_publisher.publish_job_submitted(job)
        if error:
            return error

        return None

### EOF
