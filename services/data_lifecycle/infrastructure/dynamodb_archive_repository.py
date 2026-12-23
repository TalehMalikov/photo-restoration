# dynamodb_archive_repository.py
#
# ArchiveRepository implementation backed by DynamoDB
#
# Author: Taleh Malikov
##

from botocore.exceptions import ClientError
from boto3.dynamodb.conditions import Key

from shared_kernel.job_id import JobId
from shared_kernel.user_id import UserId
from services.data_lifecycle.domain.archived_result import ArchivedResult
from services.data_lifecycle.domain.archive_repository import ArchiveRepository
from services.data_lifecycle.domain.value_objects import ArchivedResultStatus, RetrievalTier


def _to_item(archived_result):
    """
    :param archived_result: an ArchivedResult aggregate
    :return: its DynamoDB item representation
    """
    item = {
        "job_id": archived_result.job_id.value,
        "user_id": archived_result.user_id.value,
        "s3_key_result_file": archived_result.s3_key_result_file,
        "glacier_archive_id": archived_result.glacier_archive_id,
        "archive_status": archived_result.status.value,
    }
    if archived_result.retrieval_tier:
        item["retrieval_tier"] = archived_result.retrieval_tier.value
    return item


def _to_archived_result(item):
    """
    :param item: a DynamoDB item
    :return: the ArchivedResult aggregate it represents
    """
    return ArchivedResult(
        job_id=JobId.from_string(item["job_id"]),
        user_id=UserId.from_string(item["user_id"]),
        s3_key_result_file=item["s3_key_result_file"],
        glacier_archive_id=item["glacier_archive_id"],
        status=ArchivedResultStatus(item["archive_status"]),
        retrieval_tier=RetrievalTier(item["retrieval_tier"]) if item.get("retrieval_tier") else None,
    )


class DynamoDbArchiveRepository(ArchiveRepository):
    """ArchiveRepository implementation backed by DynamoDB."""

    def __init__(self, dynamodb, table_name, user_index_name):
        """
        :param dynamodb: boto3 DynamoDB resource
        :param table_name: name of the archive table
        :param user_index_name: name of the GSI used to query archives by user_id
        """
        self.table = dynamodb.Table(table_name)
        self.user_index_name = user_index_name

    def save(self, archived_result):
        """
        :param archived_result: the ArchivedResult to save
        :return: error message on failure, or None on success
        """
        try:
            self.table.put_item(Item=_to_item(archived_result))
            return None
        except ClientError as e:
            return f"dynamodb save error: {str(e)}"

    def get_by_job_id(self, job_id):
        """
        :param job_id: ID of the job whose archive record to fetch
        :return: (error message, None) on failure, or (None, ArchivedResult or None) on success
        """
        try:
            response = self.table.get_item(Key={"job_id": job_id.value})
            item = response.get("Item")
            return None, (_to_archived_result(item) if item else None)
        except ClientError as e:
            return f"dynamodb get error: {str(e)}", None

    def list_by_user(self, user_id):
        """
        :param user_id: ID of the user whose archived results to list
        :return: (error message, None) on failure, or (None, list of ArchivedResults) on success
        """
        try:
            response = self.table.query(
                IndexName=self.user_index_name,
                KeyConditionExpression=Key("user_id").eq(user_id.value),
            )
            return None, [_to_archived_result(item) for item in response.get("Items", [])]
        except ClientError as e:
            return f"dynamodb query error: {str(e)}", None

    def update(self, archived_result):
        """
        Only updates a record that still exists: if a restore finished (and
        deleted the record) first, writing it back would leave a ghost.
        :param archived_result: the ArchivedResult with updated fields
        :return: error message on failure, or None on success
        """
        try:
            self.table.put_item(Item=_to_item(archived_result), ConditionExpression="attribute_exists(job_id)")
            return None
        except ClientError as e:
            return f"dynamodb update error: {str(e)}"

    def delete(self, job_id):
        """
        :param job_id: ID of the job whose archive record to delete
        :return: error message on failure, or None on success
        """
        try:
            self.table.delete_item(Key={"job_id": job_id.value})
            return None
        except ClientError as e:
            return f"dynamodb delete error: {str(e)}"

### EOF
