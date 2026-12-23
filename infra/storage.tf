# storage.tf
#
# S3 buckets for job inputs/results, and the Glacier vault Data Lifecycle
# archives free-tier results into.
#
# Author: Taleh Malikov
##

resource "aws_s3_bucket" "inputs" {
  bucket = "${var.project_name}-${var.environment}-inputs"

  tags = {
    Name = "${var.project_name}-${var.environment}-inputs"
  }
}

# Browsers POST photos straight to this bucket with a presigned policy.
resource "aws_s3_bucket_cors_configuration" "inputs" {
  bucket = aws_s3_bucket.inputs.id

  cors_rule {
    allowed_methods = ["POST"]
    allowed_origins = [var.web_origin]
    allowed_headers = ["*"]
  }
}

resource "aws_s3_bucket" "results" {
  bucket = "${var.project_name}-${var.environment}-results"

  tags = {
    Name = "${var.project_name}-${var.environment}-results"
  }
}

resource "aws_s3_bucket_versioning" "results" {
  bucket = aws_s3_bucket.results.id

  versioning_configuration {
    # A result file gets deleted once archived to Glacier (or once
    # restored-then-cleaned-up) - versioning means an accidental delete
    # doesn't lose the object outright, matching the "never silently lose
    # a premium user's data" guarantee documented in Data Lifecycle.
    status = "Enabled"
  }
}

resource "aws_s3_bucket_public_access_block" "inputs" {
  bucket = aws_s3_bucket.inputs.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_public_access_block" "results" {
  bucket = aws_s3_bucket.results.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "inputs" {
  bucket = aws_s3_bucket.inputs.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "results" {
  bucket = aws_s3_bucket.results.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_glacier_vault" "archive" {
  name = "${var.project_name}-${var.environment}-archive"

  # Notifies this topic whenever an initiated retrieval job completes.
  # Data Lifecycle's restore Lambda subscribes to it (see lambda.tf).
  notification {
    sns_topic = aws_sns_topic.restore.arn
    events    = ["ArchiveRetrievalCompleted"]
  }
}

### EOF
