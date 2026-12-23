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
#   restore topic             -> Glacier's own vault-notification topic -> Lambda
#
# NOTE: the Restoration worker only publishes JobSubmitted today - it doesn't
# yet publish a JobCompleted event, and nothing yet creates the EventBridge
# Scheduler entry that would eventually publish to archive_eligible after
# the free-tier retention window. Those topics are provisioned here ahead
# of that application-layer wiring (tracked separately, see docs/architecture).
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

# --- Restoration worker's queue ---

resource "aws_sqs_queue" "job_requests_dlq" {
  name                      = "${var.project_name}-${var.environment}-job-requests-dlq"
  message_retention_seconds = 1209600 # 14 days
}

resource "aws_sqs_queue" "job_requests" {
  name                       = "${var.project_name}-${var.environment}-job-requests"
  visibility_timeout_seconds = 900 # restorer runs can take a while; keep this above worst-case run time

  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.job_requests_dlq.arn
    maxReceiveCount      = 5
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
# second load balancer. Using plain "http" here (not "https") because the
# ALB only has its auto-generated *.elb.amazonaws.com DNS name - ACM can't
# issue a certificate for that. Once this sits behind a real domain, switch
# the ALB to an HTTPS listener with an ACM cert and these to protocol = "https".

resource "aws_sns_topic_subscription" "job_completed_to_notification" {
  topic_arn              = aws_sns_topic.job_completed.arn
  protocol                = "http"
  endpoint                = "http://${aws_lb.main.dns_name}/send-email-request"
  endpoint_auto_confirms  = true
}

resource "aws_sns_topic_subscription" "archive_eligible_to_data_lifecycle" {
  topic_arn              = aws_sns_topic.archive_eligible.arn
  protocol                = "http"
  endpoint                = "http://${aws_lb.main.dns_name}/archive"
  endpoint_auto_confirms  = true
}

resource "aws_sns_topic_subscription" "subscription_activated_to_identity" {
  topic_arn              = aws_sns_topic.subscription_activated.arn
  protocol                = "http"
  endpoint                = "http://${aws_lb.main.dns_name}/subscription-activated"
  endpoint_auto_confirms  = true
}

resource "aws_sns_topic_subscription" "subscription_activated_to_thaw" {
  topic_arn              = aws_sns_topic.subscription_activated.arn
  protocol                = "http"
  endpoint                = "http://${aws_lb.main.dns_name}/thaw"
  endpoint_auto_confirms  = true
}

### EOF
