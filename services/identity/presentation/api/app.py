# app.py
#
# Standalone FastAPI app wrapping the Identity API router so it can run
# as its own deployable - matches the identity-api ECS Fargate service
# in infra/compute.tf and its own Dockerfile. main.py includes `router`
# directly instead for the assembled single-process app; this file is
# the real, independent entrypoint a container actually runs.
#
# Author: Taleh Malikov
##

from contextlib import asynccontextmanager

from fastapi import FastAPI

from services.identity.infrastructure.postgres_user_repository import ensure_schema
from services.identity.presentation.api.routes import _get_db_connection, router


@asynccontextmanager
async def _lifespan(_app):
    """Makes sure the accounts schema exists before serving requests."""
    connection = _get_db_connection()
    ensure_schema(connection)
    connection.close()
    yield


app = FastAPI(title="Identity API", lifespan=_lifespan)
app.include_router(router)


@app.get("/")
def health():
    """Health check endpoint."""
    return {"message": "Identity API"}

### EOF
