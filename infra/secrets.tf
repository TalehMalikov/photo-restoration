# secrets.tf
#
# Secrets Manager entries for the credentials that must never be a plain
# ECS environment variable: Stripe's secret key and Globus's OAuth2 client
# secret. The accounts DB password doesn't need an entry here - RDS's
# manage_master_user_password already put it in Secrets Manager for us
# (see database.tf); compute.tf pulls it directly from there.
#
# Author: Taleh Malikov
##

resource "aws_secretsmanager_secret" "stripe_secret_key" {
  name = "${var.project_name}-${var.environment}-stripe-secret-key"
}

resource "aws_secretsmanager_secret_version" "stripe_secret_key" {
  secret_id     = aws_secretsmanager_secret.stripe_secret_key.id
  secret_string = var.stripe_secret_key
}

resource "aws_secretsmanager_secret" "globus_client_secret" {
  name = "${var.project_name}-${var.environment}-globus-client-secret"
}

resource "aws_secretsmanager_secret_version" "globus_client_secret" {
  secret_id     = aws_secretsmanager_secret.globus_client_secret.id
  secret_string = var.globus_client_secret
}

# Signs session tokens (common/session.py). Generated here; nobody needs to know it.
resource "random_password" "session_secret" {
  length  = 64
  special = false
}

resource "aws_secretsmanager_secret" "session_secret" {
  name = "${var.project_name}-${var.environment}-session-secret"
}

resource "aws_secretsmanager_secret_version" "session_secret" {
  secret_id     = aws_secretsmanager_secret.session_secret.id
  secret_string = random_password.session_secret.result
}

### EOF
