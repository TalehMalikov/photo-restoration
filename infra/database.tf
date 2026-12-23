# database.tf
#
# RDS Postgres (Identity/Billing's accounts database) and the DynamoDB
# tables owned by Restoration, Data Lifecycle, and Billing.
#
# Author: Taleh Malikov
##

resource "aws_db_subnet_group" "main" {
  name       = "${var.project_name}-${var.environment}-db-subnet-group"
  subnet_ids = aws_subnet.private[*].id

  tags = {
    Name = "${var.project_name}-${var.environment}-db-subnet-group"
  }
}

resource "aws_db_instance" "accounts" {
  identifier     = "${var.project_name}-${var.environment}-accounts"
  engine         = "postgres"
  engine_version = var.db_engine_version
  instance_class = var.db_instance_class

  allocated_storage = var.db_allocated_storage
  db_name           = var.db_name
  username          = var.db_username

  # AWS-managed master password: Secrets Manager stores and rotates the
  # credential for us, so no DB password ever needs to be a Terraform
  # variable. Identity/Billing read it at container startup via the
  # secrets block on their task definitions (see compute.tf).
  manage_master_user_password = true

  db_subnet_group_name   = aws_db_subnet_group.main.name
  vpc_security_group_ids = [aws_security_group.rds.id]
  publicly_accessible    = false

  # Dev-appropriate settings - a production deployment would set
  # deletion_protection = true and skip_final_snapshot = false.
  skip_final_snapshot = true
  multi_az            = false

  tags = {
    Name = "${var.project_name}-${var.environment}-accounts"
  }
}

resource "aws_dynamodb_table" "restorations" {
  name         = "${var.project_name}-${var.environment}-restorations"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "job_id"

  attribute {
    name = "job_id"
    type = "S"
  }

  attribute {
    name = "user_id"
    type = "S"
  }

  global_secondary_index {
    name            = "user-index"
    hash_key        = "user_id"
    projection_type = "ALL"
  }

  tags = {
    Name = "${var.project_name}-${var.environment}-restorations"
  }
}

resource "aws_dynamodb_table" "archive" {
  name         = "${var.project_name}-${var.environment}-archive"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "job_id"

  attribute {
    name = "job_id"
    type = "S"
  }

  attribute {
    name = "user_id"
    type = "S"
  }

  global_secondary_index {
    name            = "user-index"
    hash_key        = "user_id"
    projection_type = "ALL"
  }

  tags = {
    Name = "${var.project_name}-${var.environment}-archive"
  }
}

resource "aws_dynamodb_table" "subscriptions" {
  name         = "${var.project_name}-${var.environment}-subscriptions"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "user_id"

  attribute {
    name = "user_id"
    type = "S"
  }

  tags = {
    Name = "${var.project_name}-${var.environment}-subscriptions"
  }
}

### EOF
