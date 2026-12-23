# routes.py
#
# FastAPI routes for submitting and browsing restoration jobs
#
# Author: Taleh Malikov
##

from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, RedirectResponse

from common.aws_clients import dynamodb_resource, s3_client, s3_presign_client, sns_resource
from common.config import get_env
from common.session import get_current_user_id
from services.restoration.application.get_job_details import GetJobDetails, GetJobLog, ListJobsForUser
from services.restoration.application.submit_restoration_job import RequestUploadUrl, SubmitRestorationJob
from services.restoration.domain.value_objects import InputFile, JobSizePolicy, UserRole
from services.restoration.infrastructure.dynamodb_job_repository import DynamoDbJobRepository
from services.restoration.infrastructure.identity_client import fetch_user_role
from services.restoration.infrastructure.s3_file_storage import S3FileStorage
from services.restoration.infrastructure.sns_message_publisher import SnsJobEventPublisher
from shared_kernel.job_id import JobId
from shared_kernel.user_id import UserId

router = APIRouter(prefix="/jobs", tags=["restoration"])
web_router = APIRouter()

_WEB_PAGE = Path(__file__).parent.parent / "web" / "index.html"


@web_router.get("/app", include_in_schema=False)
@web_router.get("/app/jobs/{job_id}", include_in_schema=False)
def web_page():
    """Serves the single-page UI. The second path is what completion emails link to."""
    return FileResponse(_WEB_PAGE)


@web_router.get("/app/{action}", include_in_schema=False)
def identity_redirect(action: Literal["login", "logout"]):
    """Sends the browser to Identity, which is on another port in the local stack."""
    return RedirectResponse(f"{get_env('IDENTITY_PUBLIC_URL', default='')}/identity/{action}")


def get_current_user_role(user_id=Depends(get_current_user_id)):
    """
    Looks up the user's current role from Identity, rather than trusting a
    client-supplied value - a client could otherwise just claim to be
    premium and bypass the free-tier size limit.
    :param user_id: authenticated user (injected)
    :return: the user's current UserRole
    """
    identity_base_url = get_env("IDENTITY_SERVICE_URL", required=True)
    error, role_value = fetch_user_role(identity_base_url, user_id)
    if error:
        # Fail safe: an Identity lookup failure should never grant premium
        # access - worst case a premium user gets treated as free for a request.
        return UserRole.FREE
    return UserRole(role_value)


def get_job_repository():
    """
    Builds a DynamoDbJobRepository from environment config. A dependency
    function (not a module-level singleton) so tests can override it via
    app.dependency_overrides.
    :return: a JobRepository
    """
    region = get_env("AWS_REGION_NAME", default="us-east-1")
    table_name = get_env("AWS_DYNAMODB_RESTORATIONS_TABLE", required=True)
    user_index = get_env("AWS_DYNAMODB_RESTORATIONS_INDEX", required=True)
    return DynamoDbJobRepository(dynamodb_resource(region), table_name, user_index)


def get_file_storage():
    """
    :return: a FileStorage backed by S3
    """
    region = get_env("AWS_REGION_NAME", default="us-east-1")
    return S3FileStorage(s3_client(region), presign_client=s3_presign_client(region))


def get_event_publisher():
    """
    :return: a JobEventPublisher backed by SNS

    Only publish_job_submitted is ever called from this API - the worker is
    what calls publish_job_completed - but both topic ARNs are required here
    since one publisher instance handles the whole job lifecycle.
    """
    region = get_env("AWS_REGION_NAME", default="us-east-1")
    return SnsJobEventPublisher(
        sns_resource(region),
        job_requests_topic_arn=get_env("AWS_SNS_JOB_REQUESTS_TOPIC", required=True),
        job_completed_topic_arn=get_env("AWS_SNS_JOB_COMPLETED_TOPIC", required=True),
    )


def get_size_policy():
    """
    :return: a JobSizePolicy configured from the FREE_TIER_MAX_BYTES env var
    """
    max_bytes = int(get_env("FREE_TIER_MAX_BYTES", default=str(10 * 1024 * 1024)))
    return JobSizePolicy(free_tier_max_bytes=max_bytes)


@router.post("/upload-url")
def request_upload_url(
    file_name: str,
    user_id=Depends(get_current_user_id),
    file_storage=Depends(get_file_storage),
):
    """
    Generates a presigned S3 upload policy for a new job submission.
    :param file_name: name of the file the client wants to upload
    :param user_id: authenticated user (injected)
    :param file_storage: port used to generate the presigned policy (injected)
    :return: the presigned upload policy and a pre-generated job ID
    """
    inputs_bucket = get_env("AWS_S3_INPUTS_BUCKET", required=True)
    upload_expires_in = int(get_env("AWS_UPLOAD_URL_EXPIRES_IN", default="300"))

    use_case = RequestUploadUrl(file_storage=file_storage, inputs_bucket=inputs_bucket, upload_expires_in=upload_expires_in)
    error, result = use_case.execute(user_id=user_id, file_name=file_name)
    if error:
        raise HTTPException(status_code=500, detail=error)

    upload_policy, job_id = result
    return {"upload_policy": upload_policy, "job_id": job_id.value}


@router.post("")
def submit_restoration_job(
    job_id: str,
    file_name: str,
    file_size: int,
    s3_key: str,
    user_id=Depends(get_current_user_id),
    user_role=Depends(get_current_user_role),
    job_repository=Depends(get_job_repository),
    event_publisher=Depends(get_event_publisher),
    size_policy=Depends(get_size_policy),
):
    """
    Registers a job for a file already uploaded to S3, and publishes it for processing.
    :param job_id: the job ID returned by POST /jobs/upload-url
    :param file_name: name of the uploaded file
    :param file_size: size of the uploaded file, in bytes
    :param s3_key: S3 key where the file was uploaded
    :param user_id: authenticated user (injected)
    :param user_role: authenticated user's role (injected)
    :param job_repository: port used to save the job (injected)
    :param event_publisher: port used to announce the submission (injected)
    :param size_policy: enforces the free-tier size limit (injected)
    :return: confirmation with the job ID
    """
    # The key was generated by /upload-url; anything else could point at another user's photo.
    if not s3_key.startswith(f"{user_id.value}/{job_id}~"):
        raise HTTPException(status_code=400, detail="s3_key does not match this job")

    inputs_bucket = get_env("AWS_S3_INPUTS_BUCKET", required=True)
    input_file = InputFile(file_name=file_name, size_bytes=file_size, s3_bucket=inputs_bucket, s3_key=s3_key)

    use_case = SubmitRestorationJob(job_repository=job_repository, event_publisher=event_publisher, size_policy=size_policy)
    error = use_case.execute(
        job_id=JobId.from_string(job_id),
        user_id=user_id,
        user_role=user_role,
        input_file=input_file,
        submit_time=datetime.now(timezone.utc),
    )
    if error:
        raise HTTPException(status_code=400, detail=error)

    return {"job_id": job_id}


@router.get("")
def list_jobs(user_id=Depends(get_current_user_id), job_repository=Depends(get_job_repository)):
    """
    Lists all jobs belonging to the authenticated user.
    :param user_id: authenticated user (injected)
    :param job_repository: port used to fetch jobs (injected)
    :return: a list of job summaries
    """
    use_case = ListJobsForUser(job_repository=job_repository)
    error, summaries = use_case.execute(user_id)
    if error:
        raise HTTPException(status_code=500, detail=error)
    return summaries


@router.get("/{job_id}")
def get_job_details(
    job_id: str,
    user_id=Depends(get_current_user_id),
    job_repository=Depends(get_job_repository),
    file_storage=Depends(get_file_storage),
):
    """
    Fetches full details of a single job, including download links.
    :param job_id: ID of the job to fetch
    :param user_id: authenticated user (injected)
    :param job_repository: port used to fetch the job (injected)
    :param file_storage: port used to generate download URLs (injected)
    :return: job details
    """
    results_bucket = get_env("AWS_S3_RESULTS_BUCKET", required=True)
    download_expires_in = int(get_env("AWS_DOWNLOAD_URL_EXPIRES_IN", default="300"))

    use_case = GetJobDetails(
        job_repository=job_repository,
        file_storage=file_storage,
        download_expires_in=download_expires_in,
        results_bucket=results_bucket,
    )
    error, details = use_case.execute(job_id=JobId.from_string(job_id), requesting_user_id=user_id)
    if error == "job not found":
        raise HTTPException(status_code=404, detail=error)
    if error == "not authorized":
        raise HTTPException(status_code=403, detail=error)
    if error:
        raise HTTPException(status_code=500, detail=error)
    return details


@router.get("/{job_id}/log")
def get_job_log(
    job_id: str,
    user_id=Depends(get_current_user_id),
    job_repository=Depends(get_job_repository),
    file_storage=Depends(get_file_storage),
):
    """
    Fetches the log file contents for a completed job.
    :param job_id: ID of the job whose log to fetch
    :param user_id: authenticated user (injected)
    :param job_repository: port used to fetch the job (injected)
    :param file_storage: port used to read the log file (injected)
    :return: the log file's text contents
    """
    results_bucket = get_env("AWS_S3_RESULTS_BUCKET", required=True)

    use_case = GetJobLog(job_repository=job_repository, file_storage=file_storage, results_bucket=results_bucket)
    error, log_text = use_case.execute(job_id=JobId.from_string(job_id), requesting_user_id=user_id)
    if error == "job not found":
        raise HTTPException(status_code=404, detail=error)
    if error == "not authorized":
        raise HTTPException(status_code=403, detail=error)
    if error:
        raise HTTPException(status_code=500, detail=error)
    return {"log": log_text}

### EOF
