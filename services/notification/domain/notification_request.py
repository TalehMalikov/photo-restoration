# notification_request.py
#
# NotificationRequest value object
#
# Author: Taleh Malikov
##

from dataclasses import dataclass

from shared_kernel.job_id import JobId
from shared_kernel.user_id import UserId


@dataclass(frozen=True)
class NotificationRequest:
    """
    Everything needed to notify a user that their restoration job finished.
    This service is intentionally thin - there's no state machine or
    invariant to enforce here, just a fact to report.
    """

    job_id: JobId
    user_id: UserId
    complete_time: str

### EOF
