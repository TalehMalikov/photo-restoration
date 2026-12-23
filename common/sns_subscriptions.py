# sns_subscriptions.py
#
# Shared helper for confirming SNS HTTP(S) subscriptions on the webhook
# side. When a topic is first subscribed with protocol http/https, SNS
# doesn't start delivering real notifications right away - it POSTs a
# SubscriptionConfirmation message containing a SubscribeURL, and the
# subscription stays in "PendingConfirmation" until something fetches
# that URL. Every webhook needs this same handshake, so it lives here
# instead of being duplicated four times.
#
# Author: Taleh Malikov
##

import os
from urllib.parse import urlparse, urlunparse

import requests

from common.logging import get_logger

logger = get_logger(__name__)


def confirm_if_subscription_confirmation(body):
    """
    :param body: parsed JSON body of an incoming SNS POST
    :return: True if this was a SubscriptionConfirmation (and confirming
             it was attempted), False otherwise - a False return means
             the caller should keep processing the body as a real event
    """
    if body.get("Type") != "SubscriptionConfirmation":
        return False

    subscribe_url = body.get("SubscribeURL")
    if not subscribe_url:
        logger.error("SubscriptionConfirmation with no SubscribeURL")
        return True

    subscribe_url = _rewrite_for_local_endpoint(subscribe_url)

    response = requests.get(subscribe_url, timeout=5)
    if response.status_code != 200:
        logger.error(f"subscription confirmation GET failed: {response.status_code}")

    return True


def _rewrite_for_local_endpoint(url):
    """
    :param url: a SubscribeURL as returned by SNS
    :return: the same URL with its host/port swapped for AWS_ENDPOINT_URL's,
             if that's set - otherwise the url unchanged

    LocalStack hands back SubscribeURLs on "localhost.localstack.cloud",
    a hostname that only resolves to the right container from the host
    machine, not from another container on the same compose network - so
    a webhook container fetching it as-is just connects to itself and
    gets refused. A real AWS SubscribeURL points at a genuinely reachable
    sns.*.amazonaws.com host, so this is a no-op outside of LocalStack.
    """
    endpoint = os.environ.get("AWS_ENDPOINT_URL")
    if not endpoint:
        return url

    endpoint_parts = urlparse(endpoint)
    url_parts = urlparse(url)
    return urlunparse(url_parts._replace(scheme=endpoint_parts.scheme, netloc=endpoint_parts.netloc))

### EOF
