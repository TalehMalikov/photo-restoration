# handler.py
#
# Lambda entrypoint for restoring thawed objects to S3
#
# Author: Taleh Malikov
##

import json

from common.aws_clients import dynamodb_resource, s3_client
from common.config import get_env
from common.logging import get_logger
from services.data_lifecycle.application.restore_from_glacier import RestoreFromGlacier
from services.data_lifecycle.infrastructure.dynamodb_archive_repository import DynamoDbArchiveRepository
from services.data_lifecycle.infrastructure.glacier_cold_storage import GlacierColdStorage
from services.data_lifecycle.infrastructure.s3_file_storage import S3FileStorage
from shared_kernel.job_id import JobId

logger = get_logger(__name__)


def _build_use_case():
    """
    :return: a RestoreFromGlacier use case wired up from environment config
    """
    region = get_env("AWS_REGION_NAME", default="us-east-1")
    return RestoreFromGlacier(
        archive_repository=DynamoDbArchiveRepository(
            dynamodb_resource(region),
            get_env("AWS_DYNAMODB_ARCHIVE_TABLE", required=True),
            get_env("AWS_DYNAMODB_ARCHIVE_INDEX", required=True),
        ),
        cold_storage=GlacierColdStorage(s3_client(region)),
        file_storage=S3FileStorage(s3_client(region)),
        archive_bucket=get_env("AWS_S3_ARCHIVE_BUCKET", required=True),
        results_bucket=get_env("AWS_S3_RESULTS_BUCKET", required=True),
    )


def _completed_job_ids(event):
    """
    :param event: the Lambda event (SNS records, each wrapping an S3 event)
    :return: job IDs whose archive has finished being retrieved
    """
    for record in event.get("Records", []):
        try:
            s3_event = json.loads(record["Sns"]["Message"])
        except (json.JSONDecodeError, KeyError) as e:
            logger.error(f"failed to parse sns message: {e}")
            continue
        # S3 also sends a test event, with no Records, when notifications are set up.
        for s3_record in s3_event.get("Records", []):
            if s3_record.get("eventName", "").endswith("ObjectRestore:Completed"):
                yield s3_record["s3"]["object"]["key"]


def lambda_handler(event, context):
    """
    Entry point AWS Lambda calls when S3 announces that an archived object
    has been retrieved. Archives are keyed by job ID (see
    ArchiveFreeUserResult), so the object key says which job to restore.

    :param event: the Lambda event (an SNS notification wrapped in Records)
    :param context: the Lambda context object (unused)
    :raises RuntimeError: if any restore failed, so Lambda retries it
    """
    use_case = _build_use_case()
    failed = []

    for job_id in _completed_job_ids(event):
        error = use_case.execute(job_id=JobId.from_string(job_id))
        if error:
            logger.error(f"restore failed for job {job_id}: {error}")
            failed.append(job_id)
        else:
            logger.info(f"restore succeeded for job {job_id}")

    if failed:
        raise RuntimeError(f"restore failed for jobs: {', '.join(failed)}")

### EOF
