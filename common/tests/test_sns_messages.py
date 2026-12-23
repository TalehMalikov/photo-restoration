# test_sns_messages.py
#
# Webhooks must accept only messages SNS signed, from the expected topic
#
# Author: Taleh Malikov
##

import base64

import pytest
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from fastapi.testclient import TestClient

from common import sns_messages
from services.data_lifecycle.presentation.thaw_webhook import app as thaw

TOPIC = "arn:aws:sns:us-east-1:123456789012:upgraded"
KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture
def post(monkeypatch):
    monkeypatch.setenv("AWS_SNS_EXPECTED_TOPIC", TOPIC)
    monkeypatch.delenv("SNS_VERIFY_SIGNATURES", raising=False)
    monkeypatch.setattr(sns_messages, "_public_key", lambda url: KEY.public_key())

    class UseCase:
        def execute(self, user_id):
            return None

    monkeypatch.setattr(thaw, "_build_use_case", UseCase)
    client = TestClient(thaw.app)
    return lambda message: client.post("/thaw", json=message).status_code


def _message(**changes):
    body = {
        "Type": "Notification", "MessageId": "1", "TopicArn": TOPIC, "Message": '{"user_id": "alice"}',
        "Timestamp": "2026-01-01T00:00:00.000Z", "SignatureVersion": "2",
        "SigningCertURL": "https://sns.us-east-1.amazonaws.com/cert.pem", **changes,
    }
    names = ("Message", "MessageId", "Timestamp", "TopicArn", "Type")
    text = "".join(f"{n}\n{body[n]}\n" for n in names)
    body["Signature"] = base64.b64encode(KEY.sign(text.encode(), padding.PKCS1v15(), hashes.SHA256())).decode()
    return body


def test_genuine_message_is_accepted(post):
    assert post(_message()) == 200


def test_forged_messages_are_rejected(post):
    assert post({**_message(), "Message": '{"user_id": "mallory"}'}) == 403
    assert post({**_message(), "Signature": "AAAA"}) == 403
    assert post({"Type": "Notification", "TopicArn": TOPIC, "Message": "{}"}) == 403
    assert post([]) == 403


def test_validly_signed_message_from_another_topic_is_rejected(post):
    assert post(_message(TopicArn="arn:aws:sns:us-east-1:666666666666:mine")) == 403


@pytest.mark.parametrize(
    "url",
    ["http://sns.us-east-1.amazonaws.com/c.pem", "https://evil.com/c.pem", "https://sns.us-east-1.amazonaws.com.evil.com/c.pem",
     "https://sns.us-east-1.amazonaws.com@evil.com/c.pem"],
)
def test_certificate_must_come_from_aws(post, url):
    assert post(_message(SigningCertURL=url)) == 403

### EOF
