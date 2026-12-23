# iam.tf
#
# One shared ECS task execution role (pulls images, writes logs, resolves
# Secrets Manager values), plus one task role per deployable with only the
# AWS permissions that service's own code actually calls - not a single
# broad role shared across services.
#
# Author: Taleh Malikov
##

locals {
  service_names = [
    "restoration-api", "restoration-worker", "archive-webhook", "thaw-webhook",
    "notification-webhook", "identity-api", "identity-webhook", "billing-api",
  ]

  # Only services that call AWS APIs directly get a custom inline policy.
  # identity-api / identity-webhook / billing-api's Postgres and Stripe/Globus
  # calls are protected by security groups and Secrets Manager, not IAM, so
  # they're left off this map (their task role still exists, just with no
  # extra permissions beyond the trust policy).
  service_iam_statements = {
    restoration-api = [
      {
        Effect   = "Allow"
        Action   = ["s3:GetObject", "s3:PutObject"]
        Resource = ["${aws_s3_bucket.inputs.arn}/*", "${aws_s3_bucket.results.arn}/*"]
      },
      {
        # Without this, S3 answers 403 instead of 404 for an archived result.
        Effect   = "Allow"
        Action   = ["s3:ListBucket"]
        Resource = [aws_s3_bucket.results.arn]
      },
      {
        Effect   = "Allow"
        Action   = ["dynamodb:GetItem", "dynamodb:PutItem", "dynamodb:UpdateItem", "dynamodb:Query"]
        Resource = [aws_dynamodb_table.restorations.arn, "${aws_dynamodb_table.restorations.arn}/index/*"]
      },
      {
        Effect   = "Allow"
        Action   = ["sns:Publish"]
        Resource = [aws_sns_topic.job_requests.arn]
      },
    ]

    restoration-worker = [
      {
        Effect   = "Allow"
        Action   = ["s3:GetObject"]
        Resource = ["${aws_s3_bucket.inputs.arn}/*"]
      },
      {
        Effect   = "Allow"
        Action   = ["s3:PutObject"]
        Resource = ["${aws_s3_bucket.results.arn}/*"]
      },
      {
        Effect   = "Allow"
        Action   = ["dynamodb:GetItem", "dynamodb:PutItem", "dynamodb:UpdateItem", "dynamodb:Query"]
        Resource = [aws_dynamodb_table.restorations.arn, "${aws_dynamodb_table.restorations.arn}/index/*"]
      },
      {
        Effect   = "Allow"
        Action   = ["sqs:ReceiveMessage", "sqs:DeleteMessage", "sqs:GetQueueAttributes"]
        Resource = [aws_sqs_queue.job_requests.arn]
      },
      {
        Effect   = "Allow"
        Action   = ["sns:Publish"]
        Resource = [aws_sns_topic.job_completed.arn]
      },
      # scheduler:CreateSchedule/DeleteSchedule/GetSchedule + iam:PassRole are
      # granted separately in scheduler.tf, alongside the schedule group and
      # invocation role they depend on.
    ]

    archive-webhook = [
      {
        Effect   = "Allow"
        Action   = ["dynamodb:GetItem", "dynamodb:PutItem", "dynamodb:UpdateItem", "dynamodb:DeleteItem", "dynamodb:Query"]
        Resource = [aws_dynamodb_table.archive.arn, "${aws_dynamodb_table.archive.arn}/index/*"]
      },
      {
        Effect   = "Allow"
        Action   = ["s3:GetObject", "s3:DeleteObject"]
        Resource = ["${aws_s3_bucket.results.arn}/*"]
      },
      {
        Effect   = "Allow"
        Action   = ["s3:PutObject"]
        Resource = ["${aws_s3_bucket.archive.arn}/*"]
      },
    ]

    thaw-webhook = [
      {
        Effect   = "Allow"
        Action   = ["dynamodb:GetItem", "dynamodb:PutItem", "dynamodb:Query"]
        Resource = [aws_dynamodb_table.archive.arn, "${aws_dynamodb_table.archive.arn}/index/*"]
      },
      {
        Effect   = "Allow"
        Action   = ["s3:RestoreObject"]
        Resource = ["${aws_s3_bucket.archive.arn}/*"]
      },
    ]

    notification-webhook = [
      {
        Effect = "Allow"
        Action = ["ses:SendEmail", "ses:SendRawEmail"]
        # SES sending permission generally has to be "*" unless scoped to a
        # verified identity ARN - would tighten this to the verified domain
        # identity ARN in a real deployment.
        Resource = ["*"]
      },
    ]

    billing-api = [
      {
        Effect   = "Allow"
        Action   = ["dynamodb:GetItem", "dynamodb:PutItem"]
        Resource = [aws_dynamodb_table.subscriptions.arn]
      },
      {
        Effect   = "Allow"
        Action   = ["sns:Publish"]
        Resource = [aws_sns_topic.subscription_activated.arn]
      },
    ]
  }
}

data "aws_iam_policy_document" "ecs_assume_role" {
  statement {
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["ecs-tasks.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "ecs_task_execution" {
  name               = "${var.project_name}-${var.environment}-ecs-task-execution"
  assume_role_policy = data.aws_iam_policy_document.ecs_assume_role.json
}

resource "aws_iam_role_policy_attachment" "ecs_task_execution_managed" {
  role       = aws_iam_role.ecs_task_execution.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

# The execution role (not the task role) is what resolves `secrets` block
# ARNs into env vars at container startup, so it needs read access to the
# specific secrets referenced across every task definition.
resource "aws_iam_role_policy" "ecs_task_execution_secrets" {
  name = "${var.project_name}-${var.environment}-ecs-task-execution-secrets"
  role = aws_iam_role.ecs_task_execution.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = ["secretsmanager:GetSecretValue"]
        Resource = [
          aws_secretsmanager_secret.stripe_secret_key.arn,
          aws_secretsmanager_secret.globus_client_secret.arn,
          aws_secretsmanager_secret.session_secret.arn,
          aws_db_instance.accounts.master_user_secret[0].secret_arn,
        ]
      }
    ]
  })
}

resource "aws_iam_role" "ecs_task" {
  for_each           = toset(local.service_names)
  name               = "${var.project_name}-${var.environment}-${each.key}-task-role"
  assume_role_policy = data.aws_iam_policy_document.ecs_assume_role.json
}

resource "aws_iam_role_policy" "ecs_task" {
  for_each = local.service_iam_statements
  name     = "${var.project_name}-${var.environment}-${each.key}-task-policy"
  role     = aws_iam_role.ecs_task[each.key].id

  policy = jsonencode({
    Version   = "2012-10-17"
    Statement = each.value
  })
}

### EOF
