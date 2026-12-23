# main.py
#
# Top-level entrypoint that assembles all five services' HTTP surfaces
# into one runnable app - lets the whole system be demoed or developed
# against as a single process, without spinning up eight containers.
# Production still deploys each service as its own Fargate service (see
# infra/); this is a convenience layer on top of that, not a replacement
# for it.
#
# Author: Taleh Malikov
##

from fastapi import FastAPI

from services.restoration.presentation.api.routes import router as restoration_router
from services.restoration.presentation.api.routes import web_router
from services.billing.presentation.api.routes import router as billing_router
from services.data_lifecycle.presentation.archive_webhook.app import app as archive_webhook_app
from services.data_lifecycle.presentation.thaw_webhook.app import app as thaw_webhook_app
from services.identity.presentation.api.routes import router as identity_router
from services.identity.presentation.webhook.app import app as identity_webhook_app
from services.notification.presentation.webhook.app import app as notification_webhook_app


# Every standalone FastAPI app auto-generates these - merging them in
# verbatim would give the assembled app four dead copies of each, so
# they're skipped in favor of the assembled app's own single set.
_FRAMEWORK_PATHS = {"/", "/openapi.json", "/docs", "/docs/oauth2-redirect", "/redoc"}


def _merge_routes(app, other_app):
    """
    Copies another FastAPI app's own routes onto app at their original
    paths, skipping the auto-generated health/docs/openapi routes every
    standalone FastAPI app carries so they don't pile up as dead duplicates.
    :param app: the assembled app to add routes to
    :param other_app: a standalone FastAPI app (one of the webhooks) whose
        routes should be exposed at the same paths on app
    :return: None
    """
    for route in other_app.routes:
        if getattr(route, "path", None) not in _FRAMEWORK_PATHS:
            app.router.routes.append(route)


def build_app():
    """
    :return: one FastAPI app exposing every service's API and webhooks

    Restoration, Identity, and Billing's request/response APIs are true
    APIRouters, so they're included the normal way. The four webhooks
    (archive, thaw, notification, identity-subscription) were each built
    as their own small standalone FastAPI app - that's what a real
    deployment runs in its own container - so their routes are merged in
    here at their original top-level paths (/archive, /thaw,
    /send-email-request, /subscription-activated) instead of mounted
    under a prefix. That keeps this app's paths lined up exactly with the
    ALB path rules in infra/compute.tf.

    The Restoration worker has no HTTP surface (it's an SQS-polling loop),
    so it isn't part of this app - run it separately:
    `python -m services.restoration.presentation.worker.restoration_worker`
    """
    app = FastAPI(title="Photo Restoration Service")

    app.include_router(restoration_router)
    app.include_router(web_router)
    app.include_router(identity_router)
    app.include_router(billing_router)

    for webhook_app in (archive_webhook_app, thaw_webhook_app, notification_webhook_app, identity_webhook_app):
        _merge_routes(app, webhook_app)

    @app.get("/")
    def health():
        """Top-level health check."""
        return {"message": "Photo Restoration Service - all five services assembled"}

    return app


app = build_app()

### EOF
