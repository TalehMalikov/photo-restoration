# dynamodb_job_repository.py
#
# JobRepository implementation backed by DynamoDB
#
# Author: Taleh Malikov
##

from datetime import datetime, timezone

from botocore.exceptions import ClientError
from boto3.dynamodb.conditions import Key

from shared_kernel.job_id import JobId
from shared_kernel.user_id import UserId
from services.restoration.domain.job import Job
from services.restoration.domain.job_repository import JobRepository
from services.restoration.domain.value_objects import InputFile, JobStatus


def _to_item(job):
    """
    :param job: a Job aggregate
    :return: its DynamoDB item representation
    """
    item = {
        "job_id": job.job_id.value,
        "user_id": job.user_id.value,
        "input_file_name": job.input_file.file_name,
        "input_file_size": job.input_file.size_bytes,
        "s3_inputs_bucket": job.input_file.s3_bucket,
        "s3_key_input_file": job.input_file.s3_key,
        "job_status": job.status.value,
        "submit_time": int(job.submit_time.timestamp()),
    }
    if job.complete_time:
        item["complete_time"] = int(job.complete_time.timestamp())
    if job.s3_key_result_file:
        item["s3_key_result_file"] = job.s3_key_result_file
    if job.s3_key_log_file:
        item["s3_key_log_file"] = job.s3_key_log_file
    return item


def _to_job(item):
    """
    :param item: a DynamoDB item
    :return: the Job aggregate it represents
    """
    return Job(
        job_id=JobId.from_string(item["job_id"]),
        user_id=UserId.from_string(item["user_id"]),
        input_file=InputFile(
            file_name=item["input_file_name"],
            size_bytes=int(item["input_file_size"]),
            s3_bucket=item["s3_inputs_bucket"],
            s3_key=item["s3_key_input_file"],
        ),
        status=JobStatus(item["job_status"]),
        submit_time=datetime.fromtimestamp(int(item["submit_time"]), tz=timezone.utc),
        complete_time=(
            datetime.fromtimestamp(int(item["complete_time"]), tz=timezone.utc)
            if item.get("complete_time")
            else None
        ),
        s3_key_result_file=item.get("s3_key_result_file"),
        s3_key_log_file=item.get("s3_key_log_file"),
    )


class DynamoDbJobRepository(JobRepository):
    """JobRepository implementation backed by DynamoDB."""

    def __init__(self, dynamodb, table_name, user_index_name):
        """
        :param dynamodb: boto3 DynamoDB resource
        :param table_name: name of the restorations table
        :param user_index_name: name of the GSI used to query jobs by user_id
        """
        self.table = dynamodb.Table(table_name)
        self.user_index_name = user_index_name

    def save(self, job):
        """
        :param job: the Job to save
        :return: error message on failure, or None on success
        """
        try:
            self.table.put_item(Item=_to_item(job))
            return None
        except ClientError as e:
            return f"dynamodb save error: {str(e)}"

    def get_by_id(self, job_id):
        """
        :param job_id: ID of the job to fetch
        :return: (error message, None) on failure, or (None, Job or None) on success
        """
        try:
            response = self.table.get_item(Key={"job_id": job_id.value})
            item = response.get("Item")
            return None, (_to_job(item) if item else None)
        except ClientError as e:
            return f"dynamodb get error: {str(e)}", None

    def list_by_user(self, user_id):
        """
        :param user_id: ID of the user whose jobs to list
        :return: (error message, None) on failure, or (None, list of Jobs) on success
        """
        try:
            response = self.table.query(
                IndexName=self.user_index_name,
                KeyConditionExpression=Key("user_id").eq(user_id.value),
            )
            return None, [_to_job(item) for item in response.get("Items", [])]
        except ClientError as e:
            return f"dynamodb query error: {str(e)}", None

    def update(self, job, expected_status):
        """
        :param job: the Job with updated fields
        :param expected_status: status the job is expected to currently have in storage
        :return: error message on failure (including a status mismatch), or None on success
        """
        try:
            self.table.put_item(
                Item=_to_item(job),
                ConditionExpression="job_status = :expected_status",
                ExpressionAttributeValues={":expected_status": expected_status.value},
            )
            return None
        except ClientError as e:
            if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
                return "job status changed since it was last read"
            return f"dynamodb update error: {str(e)}"

### EOF
