# app.py
#
# Fills in for the few outside services LocalStack's free version doesn't
# run, so the whole system works on one machine. Local stack only - never
# deployed. The real application code is unchanged and unaware of it.
#
#   - Sign-in provider: a stand-in for Globus Auth (any name/email works)
#   - EventBridge Scheduler: LocalStack stores schedules but never fires them
#   - Lambda: runs the real restore handler when S3 says a file is retrieved
#
# Author: Taleh Malikov
##

import html
import secrets
import threading
import time
import uuid
from datetime import datetime, timezone
from urllib.parse import urlencode

from fastapi import Depends, FastAPI, Form, Header, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse

from common.aws_clients import scheduler_client, sns_resource
from common.config import get_env
from common.logging import get_logger
from common.sns_messages import read_sns_message
from common.sns_subscriptions import confirm_if_subscription_confirmation
from services.data_lifecycle.presentation.restore_lambda.handler import lambda_handler

logger = get_logger(__name__)
app = FastAPI(title="Local cloud")
_codes = {}
_tokens = {}


@app.get("/")
def health():
    """Health check endpoint."""
    return {"message": "Local cloud"}


# --- Sign-in provider ---


@app.get("/authorize", response_class=HTMLResponse)
def authorize(redirect_uri: str, state: str):
    """Shows a sign-in form in place of the real provider's login page."""
    return f"""<!doctype html><meta name="viewport" content="width=device-width"><title>Local sign-in</title>
<body style="font:18px Georgia,serif;background:#fff6e6;color:#3b2314;max-width:380px;margin:12vh auto;padding:20px">
<h1>Local sign-in</h1><p>Stands in for the real login page. The same email always gets the same account.</p>
<form action="/approve"><input type="hidden" name="redirect_uri" value="{html.escape(redirect_uri)}">
<input type="hidden" name="state" value="{html.escape(state)}">
<p><label>Name<br><input name="name" value="Demo User" required style="font:inherit;width:100%"></label></p>
<p><label>Email<br><input name="email" type="email" value="demo@example.com" required style="font:inherit;width:100%"></label></p>
<button style="font:inherit;background:#c8451b;color:#fff;border:0;border-radius:10px;padding:12px 24px">Sign in</button></form>"""


@app.get("/approve")
def approve(redirect_uri: str, state: str, name: str, email: str):
    """Redirects back to Identity with a one-time code, as the real provider does."""
    if redirect_uri != get_env("GLOBUS_REDIRECT_URI", required=True):
        raise HTTPException(status_code=400, detail="unregistered redirect_uri")
    code = secrets.token_urlsafe(16)
    _codes[code] = {"sub": str(uuid.uuid5(uuid.NAMESPACE_URL, email.lower())), "name": name, "email": email}
    return RedirectResponse(f"{redirect_uri}?{urlencode({'code': code, 'state': state})}")


@app.post("/token")
def token(code: str = Form(...)):
    """Exchanges a one-time code for an access token."""
    if code not in _codes:
        raise HTTPException(status_code=400, detail="invalid code")
    access_token = secrets.token_urlsafe(16)
    _tokens[access_token] = _codes.pop(code)
    return {"access_token": access_token}


@app.get("/userinfo")
def userinfo(authorization: str = Header("")):
    """Returns the signed-in person's details."""
    person = _tokens.get(authorization.removeprefix("Bearer "))
    if person is None:
        raise HTTPException(status_code=401)
    return person


# --- Lambda ---


@app.post("/restore-lambda")
def restore_lambda(body=Depends(read_sns_message)):
    """Hands an SNS message to the real Lambda handler, wrapped the way AWS wraps it."""
    if not confirm_if_subscription_confirmation(body):
        lambda_handler({"Records": [{"Sns": {"Message": body["Message"]}}]}, None)
    return {"message": "ok"}


# --- EventBridge Scheduler ---


def _fire_due_schedules():
    """Publishes every schedule whose time has come, then deletes it."""
    region, group = get_env("AWS_REGION_NAME", required=True), get_env("AWS_SCHEDULER_GROUP_NAME", required=True)
    scheduler = scheduler_client(region)
    for page in scheduler.get_paginator("list_schedules").paginate(GroupName=group):
        for summary in page["Schedules"]:
            schedule = scheduler.get_schedule(GroupName=group, Name=summary["Name"])
            due = datetime.strptime(schedule["ScheduleExpression"], "at(%Y-%m-%dT%H:%M:%S)").replace(tzinfo=timezone.utc)
            if due <= datetime.now(timezone.utc):
                sns_resource(region).Topic(schedule["Target"]["Arn"]).publish(Message=schedule["Target"]["Input"])
                scheduler.delete_schedule(GroupName=group, Name=summary["Name"])
                logger.info(f"fired {summary['Name']}")


def _run_scheduler():
    while True:
        try:
            _fire_due_schedules()
        except Exception as e:  # LocalStack may still be starting; try again
            logger.error(f"scheduler: {e}")
        time.sleep(2)


threading.Thread(target=_run_scheduler, daemon=True).start()

### EOF
