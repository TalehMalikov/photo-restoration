# scheduler.tf
#
# EventBridge Scheduler for the free-tier archive delay (see
# docs/architecture for the full ADR-003 reasoning: a one-time schedule per
# job, created the moment that job completes, firing once its retention
# window expires).
#
# Terraform only provisions the schedule GROUP and the IAM plumbing here -
# it can't create the individual per-job schedules themselves, since each
# one needs a job-specific target time that only exists at runtime. That
# per-job `CreateSchedule` call is application code the Restoration worker
# makes when a job completes (not yet wired up - see infra/README.md).
#
# Author: Taleh Malikov
##

resource "aws_scheduler_schedule_group" "archive_delay" {
  name = "${var.project_name}-${var.environment}-archive-delay"
}

data "aws_iam_policy_document" "scheduler_assume_role" {
  statement {
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["scheduler.amazonaws.com"]
    }
  }
}

# The role EventBridge Scheduler itself assumes when a schedule fires, to
# publish to the archive_eligible topic on the worker's behalf.
resource "aws_iam_role" "scheduler_invocation" {
  name               = "${var.project_name}-${var.environment}-scheduler-invocation"
  assume_role_policy = data.aws_iam_policy_document.scheduler_assume_role.json
}

resource "aws_iam_role_policy" "scheduler_invocation" {
  name = "${var.project_name}-${var.environment}-scheduler-invocation-policy"
  role = aws_iam_role.scheduler_invocation.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["sns:Publish"]
        Resource = [aws_sns_topic.archive_eligible.arn]
      }
    ]
  })
}

# Lets the Restoration worker create/delete/read schedules in this group, and
# pass the invocation role above to EventBridge Scheduler when it does.
resource "aws_iam_role_policy" "restoration_worker_scheduler" {
  name = "${var.project_name}-${var.environment}-restoration-worker-scheduler-policy"
  role = aws_iam_role.ecs_task["restoration-worker"].id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["scheduler:CreateSchedule", "scheduler:DeleteSchedule", "scheduler:GetSchedule"]
        Resource = ["${aws_scheduler_schedule_group.archive_delay.arn}/*"]
      },
      {
        Effect   = "Allow"
        Action   = ["iam:PassRole"]
        Resource = [aws_iam_role.scheduler_invocation.arn]
      }
    ]
  })
}

### EOF
