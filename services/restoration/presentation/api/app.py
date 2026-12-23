# app.py
#
# Standalone FastAPI app wrapping the Restoration API router so it can
# run as its own deployable - matches the restoration-api ECS Fargate
# service in infra/compute.tf and its own Dockerfile. main.py includes
# `router` directly instead for the assembled single-process app; this
# file is the real, independent entrypoint a container actually runs.
#
# Author: Taleh Malikov
##

from fastapi import FastAPI

from services.restoration.presentation.api.routes import router, web_router

app = FastAPI(title="Restoration API")
app.include_router(router)
app.include_router(web_router)


@app.get("/")
def health():
    """Health check endpoint."""
    return {"message": "Restoration API"}

### EOF
