# routes.py
#
# FastAPI routes/dependencies for login, callback, and profile
#
# Author: Taleh Malikov
##

import psycopg2
from fastapi import APIRouter, HTTPException, Query

from common.config import get_env
from services.identity.application.authenticate_user import AuthenticateUser
from services.identity.application.get_user_profile import GetUserProfile
from services.identity.infrastructure.globus_identity_provider import GlobusIdentityProvider
from services.identity.infrastructure.postgres_user_repository import PostgresUserRepository
from shared_kernel.user_id import UserId

router = APIRouter(prefix="/identity", tags=["identity"])


def _get_db_connection():
    """
    :return: a psycopg2 connection to the accounts database

    Opens a fresh connection per call - a real deployment would use a
    connection pool built once at app startup instead of reconnecting
    on every request.
    """
    return psycopg2.connect(
        host=get_env("ACCOUNTS_DATABASE_HOST", required=True),
        dbname=get_env("ACCOUNTS_DATABASE_NAME", required=True),
        user=get_env("ACCOUNTS_DATABASE_USER", required=True),
        password=get_env("ACCOUNTS_DATABASE_PASSWORD", required=True),
    )


def _get_identity_provider():
    """
    :return: a GlobusIdentityProvider wired up from environment config
    """
    return GlobusIdentityProvider(
        client_id=get_env("GLOBUS_CLIENT_ID", required=True),
        client_secret=get_env("GLOBUS_CLIENT_SECRET", required=True),
        redirect_uri=get_env("GLOBUS_REDIRECT_URI", required=True),
        token_url=get_env("GLOBUS_TOKEN_URL", default="https://auth.globus.org/v2/oauth2/token"),
        userinfo_url=get_env("GLOBUS_USERINFO_URL", default="https://auth.globus.org/v2/oauth2/userinfo"),
    )


@router.get("/login")
def login():
    """
    Builds the Globus Auth authorization URL for the client to redirect to.
    :return: the authorization URL
    """
    client_id = get_env("GLOBUS_CLIENT_ID", required=True)
    redirect_uri = get_env("GLOBUS_REDIRECT_URI", required=True)
    authorize_url = get_env("GLOBUS_AUTHORIZE_URL", default="https://auth.globus.org/v2/oauth2/authorize")
    return {"authorize_url": f"{authorize_url}?client_id={client_id}&redirect_uri={redirect_uri}&response_type=code"}


@router.get("/callback")
def callback(code: str = Query(...)):
    """
    Handles the redirect back from Globus Auth after a successful login.

    Note: a real deployment would set a signed session cookie or issue a
    JWT here for the client to use on subsequent requests - that's not
    wired up yet, so this just returns the resolved profile directly.
    :param code: authorization code Globus Auth appended to the redirect
    :return: the authenticated user's profile
    """
    use_case = AuthenticateUser(
        identity_provider=_get_identity_provider(), user_repository=PostgresUserRepository(_get_db_connection())
    )
    error, profile = use_case.execute(code)
    if error:
        raise HTTPException(status_code=401, detail=error)

    return {
        "identity_id": profile.identity_id.value,
        "name": profile.name,
        "email": profile.email,
        "institution": profile.institution,
        "role": profile.role.value,
    }


@router.get("/profile/{identity_id}")
def get_profile(identity_id: str):
    """
    Fetches a user's profile - this is the endpoint other services should
    call instead of reading the accounts database directly (see
    Notification's RdsProfileLookup, which is a temporary stand-in for this).
    :param identity_id: ID of the user to fetch
    :return: the user's profile
    """
    use_case = GetUserProfile(user_repository=PostgresUserRepository(_get_db_connection()))
    error, profile = use_case.execute(UserId.from_string(identity_id))
    if error:
        raise HTTPException(status_code=404, detail=error)

    return {
        "identity_id": profile.identity_id.value,
        "name": profile.name,
        "email": profile.email,
        "institution": profile.institution,
        "role": profile.role.value,
    }

### EOF
