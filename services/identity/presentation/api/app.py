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

from fastapi import FastAPI

from services.identity.presentation.api.routes import router

app = FastAPI(title="Identity API")
app.include_router(router)


@app.get("/")
def health():
    """Health check endpoint."""
    return {"message": "Identity API"}

### EOF
