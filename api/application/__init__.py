"""Wire the local services once so request handlers never touch the driver."""

from .postgres import probe_database
from .services import ReadinessService, local_reply

readiness = ReadinessService(probe_database)

__all__ = ["local_reply", "readiness"]
