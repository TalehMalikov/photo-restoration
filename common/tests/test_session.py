# test_session.py
#
# Session tokens, and who the APIs let in with them
#
# Author: Taleh Malikov
##

import pytest
from fastapi.testclient import TestClient

from common.session import COOKIE_NAME, issue_token, verify_token
from services.identity.presentation.api import routes
from services.restoration.presentation.api.app import app as restoration_app
from shared_kernel.user_id import UserId

ALICE = UserId.from_string("alice")


@pytest.fixture(autouse=True)
def secret(monkeypatch):
    monkeypatch.setenv("SESSION_SECRET", "s" * 32)
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "test")  # never use the developer's real login
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "test")


def test_token_roundtrip_and_rejections(monkeypatch):
    token = issue_token(ALICE)
    assert verify_token(token) == ALICE
    assert verify_token(issue_token(ALICE, lifetime_seconds=-1)) is None
    for bad in ("", "x", "x.y", token + "x", "é.é", issue_token(UserId("bob")).split(".")[0] + "." + token.split(".")[1]):
        assert verify_token(bad) is None

    monkeypatch.setenv("SESSION_SECRET", "t" * 32)
    assert verify_token(token) is None


def test_short_secret_is_refused(monkeypatch):
    monkeypatch.setenv("SESSION_SECRET", "short")
    with pytest.raises(RuntimeError):
        issue_token(ALICE)


def test_api_ignores_a_claimed_user_id():
    client = TestClient(restoration_app)
    assert client.get("/jobs", headers={"X-User-Id": "alice"}).status_code == 401
    assert client.get("/jobs", cookies={COOKIE_NAME: "forged.token"}).status_code == 401


def test_job_must_use_its_own_upload_key(monkeypatch):
    for name in ("AWS_DYNAMODB_RESTORATIONS_TABLE", "AWS_DYNAMODB_RESTORATIONS_INDEX", "AWS_SNS_JOB_REQUESTS_TOPIC",
                 "AWS_SNS_JOB_COMPLETED_TOPIC", "IDENTITY_SERVICE_URL"):
        monkeypatch.setenv(name, "arn:aws:sns:us-east-1:1:unused" if "TOPIC" in name else "http://127.0.0.1:9")
    response = TestClient(restoration_app).post(
        "/jobs",
        params={"job_id": "j1", "file_name": "a.jpg", "file_size": 1, "s3_key": "bob/j9~secret.jpg"},
        headers={"Authorization": f"Bearer {issue_token(ALICE)}"},
    )
    assert response.status_code == 400
    assert "s3_key" in response.json()["detail"]


@pytest.fixture
def identity(monkeypatch):
    from fastapi import FastAPI

    from services.identity.tests.fakes import FakeUserRepository

    repository = FakeUserRepository()

    class Provider:
        def resolve_identity(self, code):
            return None, {"identity_id": "alice", "name": "Alice", "email": "a@example.com", "institution": ""}

    monkeypatch.setattr(routes, "_get_db_connection", lambda: None)
    monkeypatch.setattr(routes, "PostgresUserRepository", lambda _: repository)
    monkeypatch.setattr(routes, "_get_identity_provider", Provider)
    for name in ("GLOBUS_CLIENT_ID", "GLOBUS_REDIRECT_URI"):
        monkeypatch.setenv(name, "x")
    app = FastAPI()
    app.include_router(routes.router)
    return TestClient(app, base_url="https://testserver", follow_redirects=False)


def test_login_gives_a_session_that_only_reads_its_own_profile(identity):
    started = identity.get("/identity/login")
    state = started.headers["location"].split("state=")[1]

    assert identity.get("/identity/callback", params={"code": "c", "state": "wrong"}).status_code == 400
    done = identity.get("/identity/callback", params={"code": "c", "state": state})
    assert done.headers["location"] == "/app"
    cookie = next(c for c in done.headers.get_list("set-cookie") if c.startswith(COOKIE_NAME))
    assert "HttpOnly" in cookie and "Secure" in cookie and "samesite=lax" in cookie.lower()

    assert identity.get("/identity/profile/alice").json()["role"] == "free_user"
    assert identity.get("/identity/profile/bob").status_code == 403
    identity.get("/identity/logout")
    assert identity.get("/identity/profile/alice").status_code == 401

### EOF
