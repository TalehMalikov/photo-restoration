# storage.tf
#
# S3 buckets for job inputs/results, and the cold-storage bucket Data
# Lifecycle archives free-tier results into.
#
# Author: Taleh Malikov
##

# Bucket names are shared by every AWS customer, so include the account ID.
data "aws_caller_identity" "current" {}

locals {
  bucket_prefix = "${var.project_name}-${var.environment}-${data.aws_caller_identity.current.account_id}"
}

resource "aws_s3_bucket" "inputs" {
  bucket = "${local.bucket_prefix}-inputs"

  tags = {
    Name = "${local.bucket_prefix}-inputs"
  }
}

# Browsers POST photos straight to this bucket with a presigned policy.
resource "aws_s3_bucket_cors_configuration" "inputs" {
  bucket = aws_s3_bucket.inputs.id

  cors_rule {
    allowed_methods = ["POST"]
    allowed_origins = [local.public_url]
    allowed_headers = ["*"]
  }
}

resource "aws_s3_bucket" "results" {
  bucket = "${local.bucket_prefix}-results"

  tags = {
    Name = "${local.bucket_prefix}-results"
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

# "Archiving" deletes the result file, but versioning would keep (and bill
# for) the old copy forever. A week is enough to undo a mistake.
resource "aws_s3_bucket_lifecycle_configuration" "results" {
  bucket     = aws_s3_bucket.results.id
  depends_on = [aws_s3_bucket_versioning.results]

  rule {
    id     = "expire-old-versions"
    status = "Enabled"
    filter {}

    noncurrent_version_expiration {
      noncurrent_days = 7
    }
  }
}

# --- Cold storage: objects are written in the GLACIER storage class (ADR-006) ---

resource "aws_s3_bucket" "archive" {
  bucket = "${local.bucket_prefix}-archive"

  tags = {
    Name = "${local.bucket_prefix}-archive"
  }
}

resource "aws_s3_bucket_public_access_block" "archive" {
  bucket = aws_s3_bucket.archive.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# Announces finished retrievals; the restore Lambda subscribes (see lambda.tf).
resource "aws_s3_bucket_notification" "archive" {
  bucket     = aws_s3_bucket.archive.id
  depends_on = [aws_sns_topic_policy.restore]

  topic {
    topic_arn = aws_sns_topic.restore.arn
    events    = ["s3:ObjectRestore:Completed"]
  }
}

### EOF
