# sns_messages.py
#
# Reads incoming SNS webhook messages and rejects forged ones. The webhooks
# have to be publicly reachable for SNS to deliver to them, so without this
# anyone could POST "user X upgraded to Premium".
#
# Two checks: the signature proves SNS sent it, and the topic ARN proves it
# came from *our* topic - anyone can get a valid SNS signature by publishing
# to a topic of their own.
#
# Author: Taleh Malikov
##

import base64
import json
import re
from functools import lru_cache
from urllib.parse import urlparse

import requests
from cryptography import x509
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from fastapi import HTTPException, Request

from common.config import get_env
from common.logging import get_logger

logger = get_logger(__name__)

_SNS_HOST = re.compile(r"sns\.[a-z0-9-]+\.amazonaws\.com(\.cn)?")
_SIGNED_FIELDS = {
    "Notification": ("Message", "MessageId", "Subject", "Timestamp", "TopicArn", "Type"),
    "SubscriptionConfirmation": ("Message", "MessageId", "SubscribeURL", "Timestamp", "Token", "TopicArn", "Type"),
}


def _is_sns_url(url):
    """
    :param url: a URL taken from an incoming message
    :return: True if it really points at AWS SNS
    """
    parts = urlparse(url)
    return parts.scheme == "https" and _SNS_HOST.fullmatch(parts.netloc) is not None


@lru_cache(maxsize=8)
def _public_key(cert_url):
    """
    :param cert_url: verified SNS signing-certificate URL
    :return: the certificate's public key
    """
    response = requests.get(cert_url, timeout=5)
    response.raise_for_status()
    return x509.load_pem_x509_certificate(response.content).public_key()


def is_authentic(body):
    """
    :param body: parsed SNS message
    :return: True if SNS signed exactly this message
    """
    fields = _SIGNED_FIELDS.get(body.get("Type"))
    if fields is None or not _is_sns_url(body.get("SigningCertURL", "")):
        return False
    if body["Type"] == "SubscriptionConfirmation" and not _is_sns_url(body.get("SubscribeURL", "")):
        return False

    signed_text = "".join(f"{name}\n{body[name]}\n" for name in fields if body.get(name) is not None)
    algorithm = hashes.SHA256() if body.get("SignatureVersion") == "2" else hashes.SHA1()
    try:
        _public_key(body["SigningCertURL"]).verify(
            base64.b64decode(body.get("Signature", "")), signed_text.encode(), padding.PKCS1v15(), algorithm
        )
        return True
    except (InvalidSignature, ValueError, requests.RequestException) as e:
        logger.error(f"sns signature check failed: {type(e).__name__}")
        return False


async def read_sns_message(request: Request):
    """
    FastAPI dependency: the parsed SNS message, once it's known to be genuine.
    :param request: raw incoming request
    :return: the parsed message
    :raises HTTPException: 400 if it isn't JSON, 403 if it isn't from our topic
    """
    try:
        body = json.loads(await request.body())
    except ValueError:
        raise HTTPException(status_code=400, detail="invalid message")
    if not isinstance(body, dict) or body.get("TopicArn") != get_env("AWS_SNS_EXPECTED_TOPIC", required=True):
        raise HTTPException(status_code=403, detail="unexpected topic")
    # Only the local stack turns this off: LocalStack doesn't have AWS's certificate.
    if get_env("SNS_VERIFY_SIGNATURES", default="true") != "false" and not is_authentic(body):
        raise HTTPException(status_code=403, detail="invalid signature")
    return body

### EOF
