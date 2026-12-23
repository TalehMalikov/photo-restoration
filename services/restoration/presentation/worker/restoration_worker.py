# restoration_worker.py
#
# SQS-consuming worker that restores the photo for each pending job
#
# Author: Taleh Malikov
##

import json
import os
import subprocess
import time
from datetime import datetime, timezone

from common.aws_clients import dynamodb_resource, s3_client, scheduler_client, sns_resource, sqs_client
from common.config import get_env
from common.logging import get_logger
from services.restoration.domain.value_objects import JobStatus
from services.restoration.infrastructure.dynamodb_job_repository import DynamoDbJobRepository
from services.restoration.infrastructure.eventbridge_archive_scheduler import EventBridgeArchiveScheduler
from services.restoration.infrastructure.s3_file_storage import S3FileStorage
from services.restoration.infrastructure.sns_message_publisher import SnsJobEventPublisher
from shared_kernel.job_id import JobId

logger = get_logger(__name__)

# A job whose worker keeps dying is marked FAILED on this attempt. Keep it
# below the queue's maxReceiveCount, or the message moves to the dead-letter
# queue first and the job stays RUNNING forever.
MAX_ATTEMPTS = 3


class RetryLater(Exception):
    """The job's outcome couldn't be saved, so its message must stay in the queue."""


def build_worker():
    """
    :return: a RestorationWorker wired up from environment config
    """
    region = get_env("AWS_REGION_NAME", default="us-east-1")
    return RestorationWorker(
        sqs=sqs_client(region),
        job_repository=DynamoDbJobRepository(
            dynamodb_resource(region),
            get_env("AWS_DYNAMODB_RESTORATIONS_TABLE", required=True),
            get_env("AWS_DYNAMODB_RESTORATIONS_INDEX", required=True),
        ),
        file_storage=S3FileStorage(s3_client(region)),
        event_publisher=SnsJobEventPublisher(
            sns_resource(region),
            job_requests_topic_arn=get_env("AWS_SNS_JOB_REQUESTS_TOPIC", required=True),
            job_completed_topic_arn=get_env("AWS_SNS_JOB_COMPLETED_TOPIC", required=True),
        ),
        archive_scheduler=EventBridgeArchiveScheduler(
            scheduler_client(region),
            schedule_group_name=get_env("AWS_SCHEDULER_GROUP_NAME", required=True),
            archive_eligible_topic_arn=get_env("AWS_SNS_ARCHIVE_ELIGIBLE_TOPIC", required=True),
            scheduler_role_arn=get_env("AWS_SCHEDULER_INVOCATION_ROLE_ARN", required=True),
        ),
        queue_url=get_env("AWS_SQS_JOB_REQUESTS_QUEUE_URL", required=True),
        results_bucket=get_env("AWS_S3_RESULTS_BUCKET", required=True),
        jobs_dir=get_env("RESTORER_JOBS_DIR", default="/tmp/restorer-jobs"),
        restorer_command=get_env("RESTORER_COMMAND", default="python restore.py"),
        # 3-minute free-tier retention window (see ADR-003).
        archive_delay_seconds=int(get_env("ARCHIVE_DELAY_SECONDS", default="180")),
        # Must stay well below the queue's visibility timeout (see _claim).
        restorer_timeout_seconds=int(get_env("RESTORER_TIMEOUT_SECONDS", default="600")),
    )


class RestorationWorker:
    """
    Polls SQS for submitted-job notifications, runs the restorer against
    each one, and updates job status as it progresses. Meant to run as a
    long-lived process (see the poll loop at the bottom of this file).
    """

    def __init__(
        self,
        sqs,
        job_repository,
        file_storage,
        event_publisher,
        archive_scheduler,
        queue_url,
        results_bucket,
        jobs_dir,
        restorer_command,
        archive_delay_seconds,
        restorer_timeout_seconds=600,
    ):
        """
        :param sqs: boto3 SQS client
        :param job_repository: port used to load/update jobs
        :param file_storage: port used to download inputs and upload results
        :param event_publisher: port used to announce job completion
        :param archive_scheduler: port used to schedule the free-tier archive check
        :param queue_url: URL of the job-requests SQS queue
        :param results_bucket: S3 bucket to upload results/logs to
        :param jobs_dir: local directory to stage job files in
        :param restorer_command: shell command used to run the restorer (e.g. "python restore.py")
        :param archive_delay_seconds: seconds to wait before a completed job becomes archive-eligible
        :param restorer_timeout_seconds: seconds the restorer may run before the job fails
        """
        self.sqs = sqs
        self.job_repository = job_repository
        self.file_storage = file_storage
        self.event_publisher = event_publisher
        self.archive_scheduler = archive_scheduler
        self.queue_url = queue_url
        self.results_bucket = results_bucket
        self.jobs_dir = jobs_dir
        self.restorer_command = restorer_command
        self.archive_delay_seconds = archive_delay_seconds
        self.restorer_timeout_seconds = restorer_timeout_seconds

    def poll_once(self):
        """
        Reads one message from SQS and processes it. Only one, because a
        message waiting behind a slow job could time out and be redelivered.
        :return: number of messages processed
        """
        response = self.sqs.receive_message(
            QueueUrl=self.queue_url,
            MaxNumberOfMessages=1,
            WaitTimeSeconds=10,
            AttributeNames=["ApproximateReceiveCount"],
        )
        messages = response.get("Messages", [])
        for message in messages:
            self._process_message(message)
        return len(messages)

    def _process_message(self, message):
        """
        Handles a single SQS message: parses it, runs the job, and deletes
        the message from the queue once the outcome is saved (success or
        failure). Otherwise SQS delivers it again after the visibility timeout.
        :param message: raw SQS message
        """
        try:
            body = json.loads(message["Body"])
            data = json.loads(body["Message"]) if "Message" in body else body
        except (json.JSONDecodeError, KeyError) as e:
            logger.error(f"failed to parse message: {e}")
            self._delete_message(message["ReceiptHandle"])
            return

        attempt = int(message.get("Attributes", {}).get("ApproximateReceiveCount", 1))
        try:
            error = self._run_job(data, attempt)
        except RetryLater as e:
            logger.error(f"leaving message in the queue: {e}")
            return
        if error:
            logger.error(error)

        self._delete_message(message["ReceiptHandle"])

    def _run_job(self, data, attempt=1):
        """
        Runs a single restoration job end to end: marks it RUNNING, downloads
        the input file, invokes the restorer, uploads results, and marks
        the job COMPLETED or FAILED.
        :param data: parsed job-submitted event data
        :param attempt: how many times SQS has delivered this message
        :return: error message on failure, or None on success
        :raises RetryLater: if the job's status couldn't be read or saved
        """
        job_id = JobId.from_string(data["job_id"])
        error, job = self.job_repository.get_by_id(job_id)
        if error:
            raise RetryLater(error)
        if job is None:
            return f"job {job_id.value} not found"

        error = self._claim(job, attempt)
        if error:
            return error

        job_dir = os.path.join(self.jobs_dir, job.user_id.value, job.job_id.value)
        os.makedirs(job_dir, exist_ok=True)
        local_input_path = os.path.join(job_dir, "photo")

        error = self._download_input(job, local_input_path)
        if error:
            self._mark_failed(job)
            return error

        error, result_path, log_path = self._run_restorer(local_input_path)
        if error:
            self._mark_failed(job)
            return error

        error, s3_key_result_file, s3_key_log_file = self._upload_outputs(job, result_path, log_path)
        if error:
            self._mark_failed(job)
            return error

        try:
            job.complete(
                s3_key_result_file=s3_key_result_file,
                s3_key_log_file=s3_key_log_file,
                complete_time=datetime.now(timezone.utc),
            )
        except Exception as e:
            return f"could not complete job {job_id.value}: {e}"

        error = self.job_repository.update(job, expected_status=JobStatus.RUNNING)
        if error:
            raise RetryLater(error)

        # The restoration itself has definitively succeeded and is persisted
        # by this point - a hiccup in either of these two downstream,
        # best-effort notifications shouldn't be reported as a job failure
        # (same reasoning as Billing's best-effort event publish, ADR-005).
        self._notify_completion(job)
        self._schedule_archive_check(job, s3_key_result_file)
        return None

    def _claim(self, job, attempt):
        """
        Takes ownership of a job: starts a PENDING one, or resumes one whose
        worker died. A redelivered message for a RUNNING job means its worker
        never finished: the restorer's time limit is shorter than the
        visibility timeout, so a living worker would have deleted it by now.
        :param job: the Job to work on
        :param attempt: how many times SQS has delivered the message
        :return: error message if the job shouldn't be run, or None to go ahead
        :raises RetryLater: if the new status couldn't be saved
        """
        if job.status == JobStatus.RUNNING and attempt > 1:
            if attempt >= MAX_ATTEMPTS:
                self._mark_failed(job)
                return f"job {job.job_id.value} failed: its worker died {attempt - 1} times"
            logger.info(f"resuming job {job.job_id.value}, attempt {attempt}")
            return None

        try:
            job.start()
        except Exception as e:
            return f"could not start job {job.job_id.value}: {e}"

        error = self.job_repository.update(job, expected_status=JobStatus.PENDING)
        if error:
            raise RetryLater(error)
        return None

    def _notify_completion(self, job):
        """
        Best-effort announcement that the job completed, for Notification to react to.
        :param job: the completed Job
        """
        error = self.event_publisher.publish_job_completed(job)
        if error:
            logger.error(f"failed to publish job-completed event for {job.job_id.value}: {error}")

    def _schedule_archive_check(self, job, s3_key_result_file):
        """
        Best-effort scheduling of the free-tier archive-eligibility check
        (see ADR-003) - starts the clock unconditionally; Data Lifecycle's
        archive webhook decides at fire-time whether the user is still free.
        :param job: the completed Job
        :param s3_key_result_file: S3 key of the job's result file
        """
        error = self.archive_scheduler.schedule_archive_check(
            job_id=job.job_id,
            user_id=job.user_id,
            results_bucket=self.results_bucket,
            s3_key_result_file=s3_key_result_file,
            delay_seconds=self.archive_delay_seconds,
        )
        if error:
            logger.error(f"failed to schedule archive check for {job.job_id.value}: {error}")

    def _download_input(self, job, local_path):
        """
        :param job: the Job whose input file should be downloaded
        :param local_path: local filesystem path to save it to
        :return: error message on failure, or None on success
        """
        error, data = self.file_storage.read_bytes(bucket=job.input_file.s3_bucket, key=job.input_file.s3_key)
        if error:
            return error
        with open(local_path, "wb") as f:
            f.write(data)
        return None

    def _run_restorer(self, input_path):
        """
        Runs the restorer command against the downloaded input file.
        :param input_path: local path of the input file
        :return: (error, None, None) on failure, or (None, result_path, log_path) on success
        """
        log_path = f"{input_path}.log"
        try:
            with open(log_path, "w") as log_file:
                subprocess.run(
                    self.restorer_command.split() + [input_path],
                    stdout=log_file,
                    stderr=subprocess.STDOUT,
                    check=True,
                    timeout=self.restorer_timeout_seconds,
                )
            result_path = f"{input_path}.restored.jpg"
            return None, result_path, log_path
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
            return f"restorer process failed: {e}", None, None

    def _upload_outputs(self, job, result_path, log_path):
        """
        :param job: the Job whose outputs are being uploaded
        :param result_path: local path of the result file
        :param log_path: local path of the log file
        :return: (error, None, None) on failure, or (None, s3_key_result_file, s3_key_log_file) on success
        """
        prefix = f"{job.user_id.value}/{job.job_id.value}"
        s3_key_result_file = f"{prefix}/{os.path.basename(result_path)}"
        s3_key_log_file = f"{prefix}/{os.path.basename(log_path)}"

        error = self._upload_file(result_path, s3_key_result_file, "image/jpeg")
        if error:
            return error, None, None

        error = self._upload_file(log_path, s3_key_log_file, "text/plain")
        if error:
            return error, None, None

        return None, s3_key_result_file, s3_key_log_file

    def _upload_file(self, local_path, s3_key, content_type):
        """
        :param local_path: local file to upload
        :param s3_key: destination key in the results bucket
        :param content_type: MIME type of the file
        :return: error message on failure, or None on success
        """
        with open(local_path, "rb") as f:
            data = f.read()
        return self.file_storage.write_bytes(
            bucket=self.results_bucket, key=s3_key, data=data, content_type=content_type
        )

    def _mark_failed(self, job):
        """
        Marks a job FAILED after a processing error.
        :param job: the Job to mark as failed
        :raises RetryLater: if the status couldn't be saved
        """
        try:
            job.fail()
        except Exception as e:
            logger.error(f"could not transition job {job.job_id.value} to FAILED: {e}")
            return

        error = self.job_repository.update(job, expected_status=JobStatus.RUNNING)
        if error:
            raise RetryLater(f"failed to persist FAILED status for job {job.job_id.value}: {error}")

    def _delete_message(self, receipt_handle):
        """
        :param receipt_handle: SQS receipt handle to delete
        """
        try:
            self.sqs.delete_message(QueueUrl=self.queue_url, ReceiptHandle=receipt_handle)
        except Exception as e:
            logger.error(f"failed to delete sqs message: {e}")


if __name__ == "__main__":
    worker = build_worker()
    logger.info("restorer worker starting")
    while True:
        processed = worker.poll_once()
        if processed == 0:
            time.sleep(1)

### EOF
