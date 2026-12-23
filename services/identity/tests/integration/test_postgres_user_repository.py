# test_postgres_user_repository.py
#
# Integration tests for PostgresUserRepository against a real Postgres -
# the one adapter that can't be exercised with moto, since there's no AWS
# API to simulate (RDS is just Postgres). Needs an actual running
# Postgres: `docker compose up postgres` (see docker-compose.yml /
# docker/README.md) covers it locally; CI brings one up as a service
# container (see .github/workflows/ci.yml). Skips itself, rather than
# failing, if it can't connect to one.
#
# Author: Taleh Malikov
##

import os

import psycopg2
import pytest

from services.identity.domain.user_profile import UserProfile, UserRole
from services.identity.infrastructure.postgres_user_repository import PostgresUserRepository
from shared_kernel.user_id import UserId


def _connect():
    return psycopg2.connect(
        host=os.environ.get("TEST_DB_HOST", "localhost"),
        port=os.environ.get("TEST_DB_PORT", "5432"),
        dbname=os.environ.get("TEST_DB_NAME", "photo_accounts"),
        user=os.environ.get("TEST_DB_USER", "photo_admin"),
        password=os.environ.get("TEST_DB_PASSWORD", "devpassword"),
        connect_timeout=3,
    )


@pytest.fixture
def repository():
    try:
        conn = _connect()
    except psycopg2.OperationalError as e:
        pytest.skip(f"no Postgres reachable for integration tests ({e}) - see docker/README.md")
        return

    with conn.cursor() as cursor:
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS profiles (
                identity_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                institution TEXT NOT NULL,
                role TEXT NOT NULL
            )
            """
        )
        cursor.execute("TRUNCATE TABLE profiles")
    conn.commit()

    yield PostgresUserRepository(conn)

    conn.close()


def _new_profile(identity_id="user-1"):
    return UserProfile.register(
        identity_id=UserId.from_string(identity_id),
        name="Ada Lovelace",
        email="ada@example.com",
        institution="Analytical Engines Ltd",
    )


def test_save_and_get_by_id_roundtrip(repository):
    profile = _new_profile()

    error = repository.save(profile)
    assert error is None

    error, fetched = repository.get_by_id(profile.identity_id)
    assert error is None
    assert fetched.identity_id == profile.identity_id
    assert fetched.name == "Ada Lovelace"
    assert fetched.email == "ada@example.com"
    assert fetched.institution == "Analytical Engines Ltd"
    assert fetched.role == UserRole.FREE


def test_get_by_id_returns_none_when_missing(repository):
    error, fetched = repository.get_by_id(UserId.from_string("no-such-user"))
    assert error is None
    assert fetched is None


def test_save_upserts_on_conflicting_identity_id(repository):
    profile = _new_profile()
    repository.save(profile)

    profile.role = UserRole.PREMIUM
    profile.institution = "New Institution"
    error = repository.save(profile)
    assert error is None

    _, fetched = repository.get_by_id(profile.identity_id)
    assert fetched.role == UserRole.PREMIUM
    assert fetched.institution == "New Institution"

### EOF
