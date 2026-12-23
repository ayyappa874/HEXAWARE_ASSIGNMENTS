"""High-level audit logging service coordinating MongoDB activity tracking."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from logging_service.activity_logger import ActivityLogger


class ActivityLogService:
    """Facade used by business services to record and query MongoDB audit trails."""

    def __init__(self, logger: ActivityLogger) -> None:
        self._logger = logger

    def record(
        self,
        operation_name: str,
        record_id: str,
        performed_by: str,
        details: Optional[Dict[str, Any]] = None,
    ) -> str:
        return self._logger.log_activity(
            operation_name=operation_name,
            record_id=record_id,
            performed_by=performed_by,
            details=details,
        )

    def get_recent(self, limit: int = 50) -> List[Dict[str, Any]]:
        return self._logger.find_logs(limit=limit)

    def search(
        self,
        record_id: Optional[str] = None,
        operation_name: Optional[str] = None,
        performed_by: Optional[str] = None,
        start_utc: Optional[datetime] = None,
        end_utc: Optional[datetime] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        return self._logger.find_logs(
            record_id=record_id,
            operation_name=operation_name,
            performed_by=performed_by,
            start_utc=start_utc,
            end_utc=end_utc,
            limit=limit,
        )

    def get_operation_counts(self) -> List[Dict[str, Any]]:
        return self._logger.count_by_operation()

    def verify_integrity(self) -> Dict[str, Any]:
        """Verify tamper-evident SHA-256 hash chain across MongoDB audit documents."""
        return self._logger.verify_chain()
