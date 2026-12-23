# compute.tf
#
# ECR repositories, the ECS Fargate cluster, one task definition + service
# per deployable, and the ALB that path-routes to the seven HTTP-facing
# ones. The restorer worker is the one deployable with no ALB target -
# it's a long-running SQS-polling loop, not a request handler.
#
# Author: Taleh Malikov
##

locals {
  container_port = 8000

  https_enabled        = var.certificate_arn != ""
  public_url           = local.https_enabled ? "https://${var.domain_name}" : "http://${aws_lb.main.dns_name}"
  identity_service_url = local.public_url

  # Path-based routing rules for the services that sit behind the ALB.
  # restoration-worker is deliberately absent - it has no HTTP surface.
  web_services = {
    restoration-api = {
      path_patterns = ["/jobs*", "/app", "/app/*"]
      priority      = 10
    }
    archive-webhook = {
      path_patterns = ["/archive*"]
      priority      = 20
    }
    thaw-webhook = {
      path_patterns = ["/thaw*"]
      priority      = 30
    }
    notification-webhook = {
      path_patterns = ["/send-email-request*"]
      priority      = 40
    }
    identity-api = {
      path_patterns = ["/identity*"]
      priority      = 50
    }
    identity-webhook = {
      path_patterns = ["/subscription-activated*"]
      priority      = 60
    }
    billing-api = {
      path_patterns = ["/billing*"]
      priority      = 70
    }
  }

  # cpu/memory per task, in Fargate's allowed (cpu, memory) pairs.
  # The worker gets more of both since it actually runs the restorer
  # subprocess; everything else is a thin FastAPI request handler.
  task_sizes = {
    restoration-api        = { cpu = 256, memory = 512 }
    restoration-worker      = { cpu = 1024, memory = 2048 }
    archive-webhook        = { cpu = 256, memory = 512 }
    thaw-webhook           = { cpu = 256, memory = 512 }
    notification-webhook  = { cpu = 256, memory = 512 }
    identity-api           = { cpu = 256, memory = 512 }
    identity-webhook       = { cpu = 256, memory = 512 }
    billing-api            = { cpu = 256, memory = 512 }
  }

  # Plain (non-secret) environment variables per service - built to match
  # exactly the get_env() calls each service's code makes.
  service_environment = {
    restoration-api = {
      AWS_REGION_NAME                = var.aws_region
      AWS_S3_INPUTS_BUCKET           = aws_s3_bucket.inputs.bucket
      AWS_S3_RESULTS_BUCKET          = aws_s3_bucket.results.bucket
      AWS_DYNAMODB_RESTORATIONS_TABLE = aws_dynamodb_table.restorations.name
      AWS_DYNAMODB_RESTORATIONS_INDEX = "user-index"
      AWS_SNS_JOB_REQUESTS_TOPIC     = aws_sns_topic.job_requests.arn
      AWS_SNS_JOB_COMPLETED_TOPIC    = aws_sns_topic.job_completed.arn
      IDENTITY_SERVICE_URL           = local.identity_service_url
      FREE_TIER_MAX_BYTES            = tostring(var.free_tier_max_bytes)
      AWS_UPLOAD_URL_EXPIRES_IN      = "300"
      AWS_DOWNLOAD_URL_EXPIRES_IN    = "300"
    }
    restoration-worker = {
      AWS_REGION_NAME                     = var.aws_region
      AWS_DYNAMODB_RESTORATIONS_TABLE       = aws_dynamodb_table.restorations.name
      AWS_DYNAMODB_RESTORATIONS_INDEX       = "user-index"
      AWS_SQS_JOB_REQUESTS_QUEUE_URL       = aws_sqs_queue.job_requests.url
      AWS_S3_RESULTS_BUCKET                = aws_s3_bucket.results.bucket
      AWS_SNS_JOB_REQUESTS_TOPIC           = aws_sns_topic.job_requests.arn
      AWS_SNS_JOB_COMPLETED_TOPIC          = aws_sns_topic.job_completed.arn
      AWS_SNS_ARCHIVE_ELIGIBLE_TOPIC       = aws_sns_topic.archive_eligible.arn
      AWS_SCHEDULER_GROUP_NAME             = aws_scheduler_schedule_group.archive_delay.name
      AWS_SCHEDULER_INVOCATION_ROLE_ARN    = aws_iam_role.scheduler_invocation.arn
      ARCHIVE_DELAY_SECONDS                = tostring(var.archive_delay_seconds)
      RESTORER_JOBS_DIR                    = "/tmp/restorer-jobs"
      RESTORER_COMMAND                     = "python restore.py"
    }
    archive-webhook = {
      AWS_REGION_NAME               = var.aws_region
      IDENTITY_SERVICE_URL          = local.identity_service_url
      AWS_DYNAMODB_ARCHIVE_TABLE    = aws_dynamodb_table.archive.name
      AWS_DYNAMODB_ARCHIVE_INDEX    = "user-index"
      AWS_S3_ARCHIVE_BUCKET         = aws_s3_bucket.archive.bucket
      AWS_SNS_EXPECTED_TOPIC        = aws_sns_topic.archive_eligible.arn
    }
    thaw-webhook = {
      AWS_REGION_NAME             = var.aws_region
      AWS_DYNAMODB_ARCHIVE_TABLE  = aws_dynamodb_table.archive.name
      AWS_DYNAMODB_ARCHIVE_INDEX  = "user-index"
      AWS_S3_ARCHIVE_BUCKET       = aws_s3_bucket.archive.bucket
      AWS_SNS_EXPECTED_TOPIC      = aws_sns_topic.subscription_activated.arn
    }
    notification-webhook = {
      AWS_REGION_NAME       = var.aws_region
      IDENTITY_SERVICE_URL  = local.identity_service_url
      MAIL_DEFAULT_SENDER   = var.mail_default_sender
      JOB_DETAILS_URL_BASE  = "${local.public_url}/app/jobs/"
      AWS_SNS_EXPECTED_TOPIC = aws_sns_topic.job_completed.arn
    }
    identity-api = {
      ACCOUNTS_DATABASE_HOST = aws_db_instance.accounts.address
      ACCOUNTS_DATABASE_NAME = var.db_name
      ACCOUNTS_DATABASE_USER = var.db_username
      GLOBUS_CLIENT_ID       = var.globus_client_id
      GLOBUS_REDIRECT_URI    = "${local.public_url}/identity/callback"
      COOKIE_SECURE          = tostring(local.https_enabled)
    }
    identity-webhook = {
      ACCOUNTS_DATABASE_HOST = aws_db_instance.accounts.address
      ACCOUNTS_DATABASE_NAME = var.db_name
      ACCOUNTS_DATABASE_USER = var.db_username
      AWS_SNS_EXPECTED_TOPIC = aws_sns_topic.subscription_activated.arn
    }
    billing-api = {
      AWS_REGION_NAME                      = var.aws_region
      AWS_DYNAMODB_SUBSCRIPTIONS_TABLE     = aws_dynamodb_table.subscriptions.name
      AWS_SNS_SUBSCRIPTION_ACTIVATED_TOPIC = aws_sns_topic.subscription_activated.arn
      STRIPE_PRICE_ID                       = var.stripe_price_id
    }
  }

  # Secrets Manager-backed environment variables per service.
  service_secrets = {
    restoration-api      = { SESSION_SECRET = aws_secretsmanager_secret.session_secret.arn }
    archive-webhook      = { SESSION_SECRET = aws_secretsmanager_secret.session_secret.arn }
    notification-webhook = { SESSION_SECRET = aws_secretsmanager_secret.session_secret.arn }
    identity-api = {
      ACCOUNTS_DATABASE_PASSWORD = "${aws_db_instance.accounts.master_user_secret[0].secret_arn}:password::"
      SESSION_SECRET = aws_secretsmanager_secret.session_secret.arn
      GLOBUS_CLIENT_SECRET       = aws_secretsmanager_secret.globus_client_secret.arn
    }
    identity-webhook = {
      ACCOUNTS_DATABASE_PASSWORD = "${aws_db_instance.accounts.master_user_secret[0].secret_arn}:password::"
    }
    billing-api = {
      SESSION_SECRET = aws_secretsmanager_secret.session_secret.arn
      STRIPE_SECRET_KEY = aws_secretsmanager_secret.stripe_secret_key.arn
    }
  }
}

# --- ECR ---

resource "aws_ecr_repository" "this" {
  for_each             = toset(local.service_names)
  name                 = "${var.project_name}-${var.environment}-${each.key}"
  image_tag_mutability = "MUTABLE"

  image_scanning_configuration {
    scan_on_push = true
  }
}

# --- ECS cluster + logging ---

resource "aws_ecs_cluster" "main" {
  name = "${var.project_name}-${var.environment}-cluster"

  setting {
    name  = "containerInsights"
    value = "enabled"
  }
}

resource "aws_cloudwatch_log_group" "this" {
  for_each          = toset(local.service_names)
  name              = "/ecs/${var.project_name}-${var.environment}-${each.key}"
  retention_in_days = 14
}

# --- Task definitions ---

resource "aws_ecs_task_definition" "this" {
  for_each                 = toset(local.service_names)
  family                   = "${var.project_name}-${var.environment}-${each.key}"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = local.task_sizes[each.key].cpu
  memory                   = local.task_sizes[each.key].memory
  execution_role_arn       = aws_iam_role.ecs_task_execution.arn
  task_role_arn            = aws_iam_role.ecs_task[each.key].arn

  container_definitions = jsonencode([
    {
      name  = each.key
      image = "${aws_ecr_repository.this[each.key].repository_url}:${var.image_tag}"

      # Web-facing services expose 8000; the worker exposes nothing.
      portMappings = contains(keys(local.web_services), each.key) ? [
        { containerPort = local.container_port, protocol = "tcp" }
      ] : []

      environment = [
        for k, v in lookup(local.service_environment, each.key, {}) : { name = k, value = v }
      ]

      secrets = [
        for k, v in lookup(local.service_secrets, each.key, {}) : { name = k, valueFrom = v }
      ]

      logConfiguration = {
        logDriver = "awslogs"
        options = {
          "awslogs-group"         = aws_cloudwatch_log_group.this[each.key].name
          "awslogs-region"        = var.aws_region
          "awslogs-stream-prefix" = each.key
        }
      }
    }
  ])
}

# --- ALB ---

resource "aws_lb" "main" {
  name               = "${var.project_name}-${var.environment}-alb"
  internal           = false
  load_balancer_type = "application"
  security_groups    = [aws_security_group.alb.id]
  subnets            = aws_subnet.public[*].id
}

resource "aws_lb_listener" "http" {
  load_balancer_arn = aws_lb.main.arn
  port              = 80
  protocol          = "HTTP"

  # With a certificate, HTTP only redirects to HTTPS.
  dynamic "default_action" {
    for_each = local.https_enabled ? [1] : []
    content {
      type = "redirect"
      redirect {
        port        = "443"
        protocol    = "HTTPS"
        status_code = "HTTP_301"
      }
    }
  }

  # No default backend - every real route is matched by a path-pattern rule
  # below; anything else gets a 404 rather than silently hitting one service.
  dynamic "default_action" {
    for_each = local.https_enabled ? [] : [1]
    content {
      type = "fixed-response"
      fixed_response {
        content_type = "text/plain"
        message_body = "not found"
        status_code  = "404"
      }
    }
  }
}

resource "aws_lb_listener" "https" {
  count             = local.https_enabled ? 1 : 0
  load_balancer_arn = aws_lb.main.arn
  port              = 443
  protocol          = "HTTPS"
  ssl_policy        = "ELBSecurityPolicy-TLS13-1-2-2021-06"
  certificate_arn   = var.certificate_arn

  default_action {
    type = "fixed-response"
    fixed_response {
      content_type = "text/plain"
      message_body = "not found"
      status_code  = "404"
    }
  }

  lifecycle {
    precondition {
      condition     = var.domain_name != ""
      error_message = "domain_name must be set when certificate_arn is."
    }
  }
}

resource "aws_lb_target_group" "this" {
  # ALB target group names are capped at 32 characters - fine at the
  # photo/dev defaults, but a longer project_name or environment combined
  # with "notification-webhook" (the longest service name) could exceed it.
  for_each    = local.web_services
  name        = "${var.project_name}-${var.environment}-${each.key}"
  port        = local.container_port
  protocol    = "HTTP"
  vpc_id      = aws_vpc.main.id
  target_type = "ip"

  health_check {
    path                = "/"
    healthy_threshold   = 2
    unhealthy_threshold = 3
    interval            = 30
    timeout             = 5
  }
}

resource "aws_lb_listener_rule" "this" {
  for_each     = local.web_services
  listener_arn = local.https_enabled ? aws_lb_listener.https[0].arn : aws_lb_listener.http.arn
  priority     = each.value.priority

  action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.this[each.key].arn
  }

  condition {
    path_pattern {
      values = each.value.path_patterns
    }
  }
}

# --- ECS services ---

resource "aws_ecs_service" "this" {
  for_each        = toset(local.service_names)
  name            = "${var.project_name}-${var.environment}-${each.key}"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.this[each.key].arn
  desired_count   = 1
  launch_type     = "FARGATE"

  network_configuration {
    subnets          = aws_subnet.private[*].id
    security_groups  = [aws_security_group.ecs_tasks.id]
    assign_public_ip = false
  }

  dynamic "load_balancer" {
    for_each = contains(keys(local.web_services), each.key) ? [1] : []
    content {
      target_group_arn = aws_lb_target_group.this[each.key].arn
      container_name    = each.key
      container_port    = local.container_port
    }
  }

  # The SNS subscriptions need the webhooks answering before they can confirm.
  wait_for_steady_state = true

  depends_on = [aws_lb_listener_rule.this, aws_nat_gateway.main, aws_route_table_association.private]
}

### EOF
