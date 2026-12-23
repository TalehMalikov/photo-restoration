# handler.py
#
# Lambda entrypoint for restoring thawed objects to S3
#
# Author: Taleh Malikov
##

import json

from common.aws_clients import dynamodb_resource, glacier_client, s3_client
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
        cold_storage=GlacierColdStorage(glacier_client(region)),
        file_storage=S3FileStorage(s3_client(region)),
        vault_name=get_env("AWS_GLACIER_VAULT_NAME", required=True),
        results_bucket=get_env("AWS_S3_RESULTS_BUCKET", required=True),
    )


def lambda_handler(event, context):
    """
    Entry point AWS Lambda calls when Glacier's retrieval-complete SNS
    notification fires. Processes every record in the event.

    Relies on `description` (set to the job_id when InitiateThaw called
    initiate_retrieval) coming back as `JobDescription` in Glacier's
    notification - that's how this handler knows which job to restore.

    :param event: the Lambda event (an SNS notification wrapped in Records)
    :param context: the Lambda context object (unused)
    """
    use_case = _build_use_case()

    for record in event.get("Records", []):
        try:
            message = json.loads(record["Sns"]["Message"])
        except (json.JSONDecodeError, KeyError) as e:
            logger.error(f"failed to parse sns message: {e}")
            continue

        glacier_job_id = message.get("JobId")
        job_id_str = message.get("JobDescription")

        if not glacier_job_id or not job_id_str:
            logger.error(f"missing required fields in message: {message}")
            continue

        error = use_case.execute(job_id=JobId.from_string(job_id_str), glacier_job_id=glacier_job_id)
        if error:
            logger.error(f"restore failed for job {job_id_str}: {error}")
        else:
            logger.info(f"restore succeeded for job {job_id_str}")

### EOF
