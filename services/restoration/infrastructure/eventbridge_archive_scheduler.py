# eventbridge_archive_scheduler.py
#
# ArchiveScheduler implementation backed by EventBridge Scheduler
#
# Author: Taleh Malikov
##

import json
from datetime import datetime, timedelta, timezone

from botocore.exceptions import ClientError


class EventBridgeArchiveScheduler:
    """
    ArchiveScheduler implementation backed by EventBridge Scheduler. Creates
    a one-time, self-deleting schedule per job (see docs/architecture/adr-003
    for why EventBridge Scheduler over Step Functions/Lambda/SQS delay)
    whose target is the archive-eligible SNS topic - Data Lifecycle's
    archive webhook is the one that decides at fire-time whether the user
    is still free-tier, so this doesn't need to know that itself.
    """

    def __init__(self, scheduler_client, schedule_group_name, archive_eligible_topic_arn, scheduler_role_arn):
        """
        :param scheduler_client: boto3 EventBridge Scheduler client
        :param schedule_group_name: name of the schedule group to create schedules in
        :param archive_eligible_topic_arn: ARN of the SNS topic the schedule publishes to when it fires
        :param scheduler_role_arn: ARN of the role EventBridge Scheduler assumes to publish to that topic
        """
        self.scheduler_client = scheduler_client
        self.schedule_group_name = schedule_group_name
        self.archive_eligible_topic_arn = archive_eligible_topic_arn
        self.scheduler_role_arn = scheduler_role_arn

    def schedule_archive_check(self, job_id, user_id, results_bucket, s3_key_result_file, delay_seconds):
        """
        :param job_id: ID of the completed job
        :param user_id: ID of the job's owner
        :param results_bucket: S3 bucket the result file lives in
        :param s3_key_result_file: S3 key of the result file
        :param delay_seconds: seconds to wait before firing
        :return: error message on failure, or None on success
        """
        fire_at = datetime.now(timezone.utc) + timedelta(seconds=delay_seconds)
        payload = {
            "job_id": job_id.value,
            "user_id": user_id.value,
            "results_bucket": results_bucket,
            "s3_key_result_file": s3_key_result_file,
        }

        try:
            self.scheduler_client.create_schedule(
                Name=f"archive-{job_id.value}",
                GroupName=self.schedule_group_name,
                # A one-time "at()" expression, not a recurring cron/rate -
                # this schedule fires once and EventBridge deletes it after.
                ScheduleExpression=f"at({fire_at.strftime('%Y-%m-%dT%H:%M:%S')})",
                FlexibleTimeWindow={"Mode": "OFF"},
                ActionAfterCompletion="DELETE",
                Target={
                    "Arn": self.archive_eligible_topic_arn,
                    "RoleArn": self.scheduler_role_arn,
                    "Input": json.dumps(payload),
                },
            )
            return None
        except ClientError as e:
            return f"eventbridge scheduler error: {str(e)}"

### EOF
