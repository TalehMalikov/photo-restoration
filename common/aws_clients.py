# aws_clients.py
#
# boto3 client/resource factories, shared across all services' infrastructure layers
#
# Author: Taleh Malikov
##

import os

import boto3
from botocore.client import Config


def _endpoint_url():
    """
    :return: AWS_ENDPOINT_URL if set, else None

    Unset in real deployments (boto3 talks to real AWS). Set to
    LocalStack's address (e.g. http://localstack:4566) for the local
    docker-compose stack, so every client/resource below points at the
    emulated services instead without any code-path branching.
    """
    return os.environ.get("AWS_ENDPOINT_URL") or None


def s3_client(region_name):
    """
    :param region_name: AWS region
    :return: a boto3 S3 client, configured for v4 presigned URL signing
    """
    return boto3.client(
        "s3",
        region_name=region_name,
        endpoint_url=_endpoint_url(),
        config=Config(signature_version="s3v4"),
    )


def s3_presign_client(region_name):
    """
    Signs URLs for browsers. Identical to s3_client on real AWS; locally,
    AWS_S3_PUBLIC_ENDPOINT_URL gives the address a browser on the host can
    reach (localhost), since the in-network "localstack" name can't be.
    :param region_name: AWS region
    :return: a boto3 S3 client used only for generating presigned URLs
    """
    return boto3.client(
        "s3",
        region_name=region_name,
        endpoint_url=os.environ.get("AWS_S3_PUBLIC_ENDPOINT_URL") or _endpoint_url(),
        config=Config(signature_version="s3v4"),
    )


def dynamodb_resource(region_name):
    """
    :param region_name: AWS region
    :return: a boto3 DynamoDB resource
    """
    return boto3.resource("dynamodb", region_name=region_name, endpoint_url=_endpoint_url())


def sns_resource(region_name):
    """
    :param region_name: AWS region
    :return: a boto3 SNS resource
    """
    return boto3.resource("sns", region_name=region_name, endpoint_url=_endpoint_url())


def sqs_client(region_name):
    """
    :param region_name: AWS region
    :return: a boto3 SQS client
    """
    return boto3.client("sqs", region_name=region_name, endpoint_url=_endpoint_url())


def glacier_client(region_name):
    """
    :param region_name: AWS region
    :return: a boto3 Glacier client
    """
    return boto3.client("glacier", region_name=region_name, endpoint_url=_endpoint_url())


def ses_client(region_name):
    """
    :param region_name: AWS region
    :return: a boto3 SES client
    """
    return boto3.client("ses", region_name=region_name, endpoint_url=_endpoint_url())


def scheduler_client(region_name):
    """
    :param region_name: AWS region
    :return: a boto3 EventBridge Scheduler client
    """
    return boto3.client("scheduler", region_name=region_name, endpoint_url=_endpoint_url())

### EOF
