# messaging.tf
#
# SNS topics and SQS queues for the choreography between services.
#
# Topology (matches what each service's code actually reads/publishes):
#   job_requests topic       -> SQS queue -> Restoration worker polls it
#   job_completed topic      -> HTTPS -> Notification webhook (/send-email-request)
#   archive_eligible topic   -> HTTPS -> Data Lifecycle archive webhook (/archive)
#   subscription_activated   -> HTTPS -> Identity webhook (/subscription-activated)
#                                     -> HTTPS -> Data Lifecycle thaw webhook (/thaw)
#   restore topic             -> S3 announces a finished Glacier retrieval -> Lambda
#
# Author: Taleh Malikov
##

resource "aws_sns_topic" "job_requests" {
  name = "${var.project_name}-${var.environment}-job-requests"
}

resource "aws_sns_topic" "job_completed" {
  name = "${var.project_name}-${var.environment}-job-completed"
}

resource "aws_sns_topic" "archive_eligible" {
  name = "${var.project_name}-${var.environment}-archive-eligible"
}

resource "aws_sns_topic" "subscription_activated" {
  name = "${var.project_name}-${var.environment}-subscription-activated"
}

resource "aws_sns_topic" "restore" {
  name = "${var.project_name}-${var.environment}-restore"
}

resource "aws_sns_topic_policy" "restore" {
  arn = aws_sns_topic.restore.arn

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect    = "Allow"
        Principal = { Service = "s3.amazonaws.com" }
        Action    = "sns:Publish"
        Resource  = aws_sns_topic.restore.arn
        Condition = {
          ArnEquals    = { "aws:SourceArn" = aws_s3_bucket.archive.arn }
          StringEquals = { "aws:SourceAccount" = data.aws_caller_identity.current.account_id }
        }
      }
    ]
  })
}

# --- Restoration worker's queue ---

resource "aws_sqs_queue" "job_requests_dlq" {
  name                      = "${var.project_name}-${var.environment}-job-requests-dlq"
  message_retention_seconds = 1209600 # 14 days
}

resource "aws_sqs_queue" "job_requests" {
  name                       = "${var.project_name}-${var.environment}-job-requests"
  visibility_timeout_seconds = 900 # must stay well above the worker's RESTORER_TIMEOUT_SECONDS (600), see its _claim method

  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.job_requests_dlq.arn
    maxReceiveCount      = 5 # keep above the worker's MAX_ATTEMPTS (3)
  })
}

resource "aws_sqs_queue_policy" "job_requests" {
  queue_url = aws_sqs_queue.job_requests.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect    = "Allow"
        Principal = { Service = "sns.amazonaws.com" }
        Action    = "sqs:SendMessage"
        Resource  = aws_sqs_queue.job_requests.arn
        Condition = {
          ArnEquals = { "aws:SourceArn" = aws_sns_topic.job_requests.arn }
        }
      }
    ]
  })
}

resource "aws_sns_topic_subscription" "job_requests_to_sqs" {
  topic_arn = aws_sns_topic.job_requests.arn
  protocol  = "sqs"
  endpoint  = aws_sqs_queue.job_requests.arn
}

# --- HTTP subscriptions into the ALB-fronted webhooks ---
# SNS delivers to a public endpoint, which is why these webhooks live
# behind the same ALB as the request/response APIs rather than needing a
# second load balancer. They reject anything SNS didn't sign
# (common/sns_messages.py). Confirming a subscription needs the webhook to be
# running already, hence the dependency on the ECS services.

resource "aws_sns_topic_subscription" "job_completed_to_notification" {
  topic_arn              = aws_sns_topic.job_completed.arn
  protocol               = local.https_enabled ? "https" : "http"
  endpoint               = "${local.public_url}/send-email-request"
  endpoint_auto_confirms = true

  confirmation_timeout_in_minutes = 5
  depends_on                      = [aws_ecs_service.this, aws_lb_listener_rule.this]
}

resource "aws_sns_topic_subscription" "archive_eligible_to_data_lifecycle" {
  topic_arn              = aws_sns_topic.archive_eligible.arn
  protocol               = local.https_enabled ? "https" : "http"
  endpoint               = "${local.public_url}/archive"
  endpoint_auto_confirms = true

  confirmation_timeout_in_minutes = 5
  depends_on                      = [aws_ecs_service.this, aws_lb_listener_rule.this]
}

resource "aws_sns_topic_subscription" "subscription_activated_to_identity" {
  topic_arn              = aws_sns_topic.subscription_activated.arn
  protocol               = local.https_enabled ? "https" : "http"
  endpoint               = "${local.public_url}/subscription-activated"
  endpoint_auto_confirms = true

  confirmation_timeout_in_minutes = 5
  depends_on                      = [aws_ecs_service.this, aws_lb_listener_rule.this]
}

resource "aws_sns_topic_subscription" "subscription_activated_to_thaw" {
  topic_arn              = aws_sns_topic.subscription_activated.arn
  protocol               = local.https_enabled ? "https" : "http"
  endpoint               = "${local.public_url}/thaw"
  endpoint_auto_confirms = true

  confirmation_timeout_in_minutes = 5
  depends_on                      = [aws_ecs_service.this, aws_lb_listener_rule.this]
}

### EOF
