#!/bin/sh
# localstack-init.sh
#
# Runs automatically inside the LocalStack container once it's ready
# (mounted to /etc/localstack/init/ready.d/). Creates the S3 buckets,
# DynamoDB tables, SNS topics, the job-requests SQS queue + its
# subscription, and the SNS -> HTTP subscriptions into the webhook
# containers - the same topology infra/storage.tf, database.tf, and
# messaging.tf set up for real (see messaging.tf's topology comment).
#
# Author: Taleh Malikov
##

set -e

REGION=us-east-1

echo "photo: provisioning LocalStack resources..."

# --- S3 ---
awslocal s3 mb s3://photo-inputs --region "$REGION"
awslocal s3 mb s3://photo-results --region "$REGION"
awslocal s3 mb s3://photo-archive --region "$REGION"

# --- EventBridge Scheduler ---
awslocal scheduler create-schedule-group --name photo-archive-delay --region "$REGION"

# --- SES (sending requires a verified sender, same as real SES) ---
awslocal ses verify-email-identity --email-address no-reply@photo.local --region "$REGION"

# --- DynamoDB ---
awslocal dynamodb create-table \
  --table-name photo-restorations \
  --attribute-definitions AttributeName=job_id,AttributeType=S AttributeName=user_id,AttributeType=S \
  --key-schema AttributeName=job_id,KeyType=HASH \
  --global-secondary-indexes '[{"IndexName":"user-index","KeySchema":[{"AttributeName":"user_id","KeyType":"HASH"}],"Projection":{"ProjectionType":"ALL"}}]' \
  --billing-mode PAY_PER_REQUEST --region "$REGION"

awslocal dynamodb create-table \
  --table-name photo-subscriptions \
  --attribute-definitions AttributeName=user_id,AttributeType=S \
  --key-schema AttributeName=user_id,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST --region "$REGION"

awslocal dynamodb create-table \
  --table-name photo-archive \
  --attribute-definitions AttributeName=job_id,AttributeType=S AttributeName=user_id,AttributeType=S \
  --key-schema AttributeName=job_id,KeyType=HASH \
  --global-secondary-indexes '[{"IndexName":"user-index","KeySchema":[{"AttributeName":"user_id","KeyType":"HASH"}],"Projection":{"ProjectionType":"ALL"}}]' \
  --billing-mode PAY_PER_REQUEST --region "$REGION"

# --- SNS topics ---
for topic in job-requests job-completed subscription-activated archive-eligible restore; do
  awslocal sns create-topic --name "photo-$topic" --region "$REGION"
done

# --- SQS: job-requests queue, subscribed to the job-requests SNS topic ---
awslocal sqs create-queue --queue-name photo-job-requests --attributes VisibilityTimeout=120 --region "$REGION"

QUEUE_ARN=$(awslocal sqs get-queue-attributes \
  --queue-url http://localhost:4566/000000000000/photo-job-requests \
  --attribute-names QueueArn --region "$REGION" \
  --query 'Attributes.QueueArn' --output text)

TOPIC_ARN=$(awslocal sns list-topics --region "$REGION" \
  --query "Topics[?ends_with(TopicArn, ':photo-job-requests')].TopicArn" --output text)

awslocal sns subscribe --topic-arn "$TOPIC_ARN" --protocol sqs --notification-endpoint "$QUEUE_ARN" --region "$REGION"

# --- SNS -> HTTP subscriptions into the webhook containers ---
# Mirrors messaging.tf's topology, but pointed at each webhook's
# in-network container name/port instead of the ALB. Each webhook
# confirms its own subscription on first delivery (see
# common/sns_subscriptions.py), so no separate confirm step is needed
# here - but SNS only tries that delivery once, so we wait for each
# container to actually be answering HTTP before subscribing it,
# rather than racing its startup.
topic_arn() {
  awslocal sns list-topics --region "$REGION" \
    --query "Topics[?ends_with(TopicArn, ':photo-$1')].TopicArn" --output text
}

wait_for_webhook() {
  for _ in $(seq 1 30); do
    curl -sf "http://$1:8000/" > /dev/null 2>&1 && return 0
    sleep 1
  done
  echo "photo: warning - $1 never came up, its subscription may not confirm" >&2
}

wait_for_webhook notification-webhook
wait_for_webhook archive-webhook
wait_for_webhook identity-webhook
wait_for_webhook thaw-webhook
wait_for_webhook local-cloud

awslocal sns subscribe \
  --topic-arn "$(topic_arn job-completed)" \
  --protocol http --notification-endpoint "http://notification-webhook:8000/send-email-request" \
  --region "$REGION"

awslocal sns subscribe \
  --topic-arn "$(topic_arn archive-eligible)" \
  --protocol http --notification-endpoint "http://archive-webhook:8000/archive" \
  --region "$REGION"

awslocal sns subscribe \
  --topic-arn "$(topic_arn subscription-activated)" \
  --protocol http --notification-endpoint "http://identity-webhook:8000/subscription-activated" \
  --region "$REGION"

awslocal sns subscribe \
  --topic-arn "$(topic_arn subscription-activated)" \
  --protocol http --notification-endpoint "http://thaw-webhook:8000/thaw" \
  --region "$REGION"

# --- Cold storage: S3 announces finished retrievals, which triggers the restore Lambda ---
awslocal sns subscribe \
  --topic-arn "$(topic_arn restore)" \
  --protocol http --notification-endpoint "http://local-cloud:8000/restore-lambda" \
  --region "$REGION"

awslocal s3api put-bucket-notification-configuration --bucket photo-archive --region "$REGION" \
  --notification-configuration "{\"TopicConfigurations\":[{\"TopicArn\":\"$(topic_arn restore)\",\"Events\":[\"s3:ObjectRestore:Completed\"]}]}"

echo "photo: LocalStack resources ready."

### EOF
