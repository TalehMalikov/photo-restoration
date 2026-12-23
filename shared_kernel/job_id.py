# job_id.py
#
# JobId value object shared across service boundaries
#
# Author: Taleh Malikov
##

import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class JobId:
    """Wraps a job's UUID so it can't be mixed up with a plain string."""

    value: str

    @staticmethod
    def new():
        """
        :return: a freshly generated JobId
        """
        return JobId(value=str(uuid.uuid4()))

    @staticmethod
    def from_string(value):
        """
        :param value: raw job ID string
        :return: a JobId wrapping the given value
        """
        uuid.UUID(value)
        return JobId(value=value)

    def __str__(self):
        return self.value

### EOF
