# session.py
#
# Signed session tokens. Identity issues one at login; every other API
# verifies it instead of trusting a caller-supplied user ID. Services also
# use one to ask Identity about the user they're working for.
#
# Format: base64url(JSON payload) "." base64url(HMAC-SHA256 of the first part)
#
# Author: Taleh Malikov
##

import base64
import hashlib
import hmac
import json
import time

from fastapi import HTTPException, Request

from common.config import get_env
from shared_kernel.user_id import UserId

COOKIE_NAME = "session"
SESSION_SECONDS = 12 * 60 * 60
_SERVICE_TOKEN_SECONDS = 60


def _sign(payload):
    """
    :param payload: the encoded payload part of a token
    :return: its base64url signature
    """
    secret = get_env("SESSION_SECRET", required=True)
    if len(secret) < 32:
        raise RuntimeError("SESSION_SECRET must be at least 32 characters")
    digest = hmac.new(secret.encode(), payload.encode(), hashlib.sha256).digest()
    return base64.urlsafe_b64encode(digest).decode()


def issue_token(user_id, lifetime_seconds=SESSION_SECONDS):
    """
    :param user_id: UserId the token should identify
    :param lifetime_seconds: seconds until it expires
    :return: a signed token string
    """
    claims = {"sub": user_id.value, "exp": int(time.time()) + lifetime_seconds}
    payload = base64.urlsafe_b64encode(json.dumps(claims).encode()).decode()
    return f"{payload}.{_sign(payload)}"


def verify_token(token):
    """
    :param token: a token string from a cookie or Authorization header
    :return: the UserId it identifies, or None if it's forged, malformed or expired
    """
    payload, _, signature = token.partition(".")
    if not hmac.compare_digest(signature.encode(), _sign(payload).encode()):
        return None
    claims = json.loads(base64.urlsafe_b64decode(payload))
    if claims["exp"] < time.time():
        return None
    return UserId.from_string(claims["sub"])


def service_headers(user_id):
    """
    :param user_id: user a service is making an internal request about
    :return: headers authorizing that request, valid for one minute
    """
    return {"Authorization": f"Bearer {issue_token(user_id, _SERVICE_TOKEN_SECONDS)}"}


def get_current_user_id(request: Request):
    """
    FastAPI dependency: the signed-in user, from a Bearer token or the session cookie.
    :param request: incoming request
    :return: a UserId
    :raises HTTPException: 401 if there's no valid session
    """
    scheme, _, token = request.headers.get("Authorization", "").partition(" ")
    if scheme.lower() != "bearer":
        token = request.cookies.get(COOKIE_NAME, "")
    user_id = verify_token(token) if token else None
    if user_id is None:
        raise HTTPException(status_code=401, detail="sign in required")
    return user_id

### EOF
