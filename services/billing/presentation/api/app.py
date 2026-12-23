# app.py
#
# Standalone FastAPI app wrapping the Billing API router so it can run
# as its own deployable - matches the billing-api ECS Fargate service
# in infra/compute.tf and its own Dockerfile. main.py includes `router`
# directly instead for the assembled single-process app; this file is
# the real, independent entrypoint a container actually runs.
#
# Author: Taleh Malikov
##

from fastapi import FastAPI

from services.billing.presentation.api.routes import router

app = FastAPI(title="Billing API")
app.include_router(router)


@app.get("/")
def health():
    """Health check endpoint."""
    return {"message": "Billing API"}

### EOF
