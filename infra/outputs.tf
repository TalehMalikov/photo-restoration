# outputs.tf
#
# Author: Taleh Malikov
##

output "alb_dns_name" {
  description = "Public DNS name of the ALB - the base URL for every HTTP-facing service"
  value       = aws_lb.main.dns_name
}

output "web_page" {
  value = "${local.public_url}/app"
}

output "globus_redirect_uri" {
  description = "Register this with Globus Auth"
  value       = "${local.public_url}/identity/callback"
}

output "ecr_repository_urls" {
  description = "ECR repository URL per service - push images here before applying"
  value       = { for k, v in aws_ecr_repository.this : k => v.repository_url }
}

output "ecs_cluster_name" {
  value = aws_ecs_cluster.main.name
}

output "rds_endpoint" {
  description = "Accounts database connection endpoint"
  value       = aws_db_instance.accounts.address
}

output "rds_master_user_secret_arn" {
  description = "Secrets Manager ARN holding the RDS master credentials"
  value       = aws_db_instance.accounts.master_user_secret[0].secret_arn
}

output "dynamodb_table_names" {
  value = {
    restorations   = aws_dynamodb_table.restorations.name
    archive       = aws_dynamodb_table.archive.name
    subscriptions = aws_dynamodb_table.subscriptions.name
  }
}

output "s3_bucket_names" {
  value = {
    inputs  = aws_s3_bucket.inputs.bucket
    results = aws_s3_bucket.results.bucket
    archive = aws_s3_bucket.archive.bucket
  }
}

output "sns_topic_arns" {
  value = {
    job_requests           = aws_sns_topic.job_requests.arn
    job_completed           = aws_sns_topic.job_completed.arn
    archive_eligible        = aws_sns_topic.archive_eligible.arn
    subscription_activated  = aws_sns_topic.subscription_activated.arn
    restore                 = aws_sns_topic.restore.arn
  }
}

output "sqs_job_requests_queue_url" {
  value = aws_sqs_queue.job_requests.url
}

output "scheduler_schedule_group_name" {
  value = aws_scheduler_schedule_group.archive_delay.name
}

output "scheduler_invocation_role_arn" {
  description = "Role the Restoration worker must pass to EventBridge Scheduler when it creates a per-job archive-delay schedule"
  value       = aws_iam_role.scheduler_invocation.arn
}

### EOF
