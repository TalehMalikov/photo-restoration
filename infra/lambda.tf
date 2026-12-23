# lambda.tf
#
# The restore Lambda: triggered by Glacier's own retrieval-completed SNS
# notification (see the vault's `notification` block in storage.tf), it
# writes the thawed archive back to S3 and cleans up the archive record.
# Only touches DynamoDB/S3/Glacier, so it doesn't need to run inside the
# VPC - keeps it off the NAT gateway and avoids ENI cold-start overhead.
#
# Author: Taleh Malikov
##

data "aws_iam_policy_document" "lambda_assume_role" {
  statement {
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "restore_lambda" {
  name               = "${var.project_name}-${var.environment}-restore-lambda"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume_role.json
}

resource "aws_iam_role_policy_attachment" "restore_lambda_logs" {
  role       = aws_iam_role.restore_lambda.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

resource "aws_iam_role_policy" "restore_lambda" {
  name = "${var.project_name}-${var.environment}-restore-lambda-policy"
  role = aws_iam_role.restore_lambda.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["dynamodb:GetItem", "dynamodb:UpdateItem", "dynamodb:DeleteItem", "dynamodb:Query"]
        Resource = [aws_dynamodb_table.archive.arn, "${aws_dynamodb_table.archive.arn}/index/*"]
      },
      {
        Effect   = "Allow"
        Action   = ["glacier:GetJobOutput", "glacier:DeleteArchive"]
        Resource = [aws_glacier_vault.archive.arn]
      },
      {
        Effect   = "Allow"
        Action   = ["s3:PutObject"]
        Resource = ["${aws_s3_bucket.results.arn}/*"]
      },
    ]
  })
}

resource "aws_lambda_function" "restore" {
  function_name = "${var.project_name}-${var.environment}-restore"
  role          = aws_iam_role.restore_lambda.arn
  handler       = "services.data_lifecycle.presentation.restore_lambda.handler.lambda_handler"
  runtime       = "python3.12"
  timeout       = 60
  memory_size   = 256

  # Built by CI as a zip of the repo's dependency-vendored source before
  # `terraform apply` - see infra/README.md for the exact packaging steps.
  filename         = var.lambda_package_path
  source_code_hash = filebase64sha256(var.lambda_package_path)

  environment {
    variables = {
      AWS_REGION_NAME             = var.aws_region
      AWS_DYNAMODB_ARCHIVE_TABLE  = aws_dynamodb_table.archive.name
      AWS_DYNAMODB_ARCHIVE_INDEX  = "user-index"
      AWS_GLACIER_VAULT_NAME      = aws_glacier_vault.archive.name
      AWS_S3_RESULTS_BUCKET       = aws_s3_bucket.results.bucket
    }
  }
}

resource "aws_lambda_permission" "allow_restore_topic" {
  statement_id  = "AllowSNSInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.restore.function_name
  principal     = "sns.amazonaws.com"
  source_arn    = aws_sns_topic.restore.arn
}

resource "aws_sns_topic_subscription" "restore_to_lambda" {
  topic_arn = aws_sns_topic.restore.arn
  protocol  = "lambda"
  endpoint  = aws_lambda_function.restore.arn
}

### EOF
