# routes.py
#
# FastAPI routes/dependencies for login, callback, and profile
#
# Author: Taleh Malikov
##

import secrets
from urllib.parse import urlencode

import psycopg2
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse

from common.config import get_env
from common.logging import get_logger
from common.session import COOKIE_NAME, SESSION_SECONDS, get_current_user_id, issue_token
from services.identity.application.authenticate_user import AuthenticateUser
from services.identity.application.get_user_profile import GetUserProfile
from services.identity.infrastructure.globus_identity_provider import GlobusIdentityProvider
from services.identity.infrastructure.postgres_user_repository import PostgresUserRepository
from shared_kernel.user_id import UserId

logger = get_logger(__name__)
router = APIRouter(prefix="/identity", tags=["identity"])

_STATE_COOKIE = "login_state"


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


def _cookies_are_secure():
    """
    :return: False only where the site is served over plain HTTP (the local stack)
    """
    return get_env("COOKIE_SECURE", default="true") != "false"


@router.get("/login")
def login():
    """
    Starts sign-in: redirects to the identity provider, remembering a random
    state so /callback can tell its own logins from ones started elsewhere.
    :return: a redirect to the identity provider
    """
    state = secrets.token_urlsafe(32)
    query = urlencode(
        {
            "client_id": get_env("GLOBUS_CLIENT_ID", required=True),
            "redirect_uri": get_env("GLOBUS_REDIRECT_URI", required=True),
            "response_type": "code",
            "scope": "openid profile email",
            "state": state,
        }
    )
    authorize_url = get_env("GLOBUS_AUTHORIZE_URL", default="https://auth.globus.org/v2/oauth2/authorize")
    response = RedirectResponse(f"{authorize_url}?{query}")
    response.set_cookie(
        _STATE_COOKIE, state, max_age=600, path="/identity", httponly=True, samesite="lax", secure=_cookies_are_secure()
    )
    return response


@router.get("/callback")
def callback(request: Request, code: str = "", state: str = ""):
    """
    Finishes sign-in: exchanges the code for the user's identity, registers
    them if they're new, and gives the browser a signed session cookie.
    :param request: incoming request (for the state cookie)
    :param code: authorization code from the identity provider (missing if the user cancelled)
    :param state: the state sent by /login
    :return: a redirect back to the web page
    """
    web_app_url = get_env("WEB_APP_URL", default="/app")
    if not code:
        return RedirectResponse(web_app_url)
    expected = request.cookies.get(_STATE_COOKIE, "")
    if not expected or not secrets.compare_digest(expected.encode(), state.encode()):
        raise HTTPException(status_code=400, detail="this sign-in link has expired, please try again")

    use_case = AuthenticateUser(
        identity_provider=_get_identity_provider(), user_repository=PostgresUserRepository(_get_db_connection())
    )
    error, profile = use_case.execute(code)
    if error:
        logger.error(error)
        raise HTTPException(status_code=401, detail="sign-in failed")

    response = RedirectResponse(web_app_url)
    response.set_cookie(
        COOKIE_NAME,
        issue_token(profile.identity_id),
        max_age=SESSION_SECONDS,
        httponly=True,
        samesite="lax",
        secure=_cookies_are_secure(),
    )
    response.delete_cookie(_STATE_COOKIE, path="/identity")
    return response


@router.get("/logout")
def logout():
    """
    :return: a redirect to the web page, with the session cookie removed
    """
    response = RedirectResponse(get_env("WEB_APP_URL", default="/app"))
    response.delete_cookie(COOKIE_NAME)
    return response


@router.get("/profile/{identity_id}")
def get_profile(identity_id: str, current_user_id=Depends(get_current_user_id)):
    """
    Fetches a user's profile - this is the endpoint other services should
    call instead of reading the accounts database directly. Only that user,
    or a service acting for them (common/session.py), may read it.
    :param identity_id: ID of the user to fetch
    :param current_user_id: user the request is authorized for (injected)
    :return: the user's profile
    """
    if identity_id != current_user_id.value:
        raise HTTPException(status_code=403, detail="not authorized")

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
