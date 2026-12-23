# value_objects.py
#
# RetrievalTier and related value objects for the Data Lifecycle domain
#
# Author: Taleh Malikov
##

from enum import Enum


class ArchivedResultStatus(str, Enum):
    """
    Lifecycle states of an ArchivedResult. There's no RESTORED state -
    once a restore completes, the record is deleted (the file just lives
    back in S3 again, same as it did before archiving).
    """

    ARCHIVED = "ARCHIVED"
    THAWING = "THAWING"


class RetrievalTier(str, Enum):
    """Which Glacier retrieval speed was used/attempted for a thaw request."""

    EXPEDITED = "Expedited"
    STANDARD = "Standard"

### EOF
