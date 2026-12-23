"""Service facade for recording and querying MongoDB audit activity logs."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from entity.employee import Employee
from exception.validation_exception import ValidationException
from logging_service.activity_logger import ActivityLogger
from util.constants import ROLE_LD_ADMIN
from util.security import require_role
from util.validators import validate_positive_int


class ActivityLogService:
    """Coordinates validated audit logging and RBAC-protected log queries."""

    def __init__(self, logger: ActivityLogger) -> None:
        self._logger = logger

    def record_operation(
        self,
        operation_name: str,
        record_id: str,
        performed_by: str,
        details: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Record a successful business operation in MongoDB."""
        return self._logger.log_activity(
            operation_name=operation_name,
            record_id=record_id,
            performed_by=performed_by,
            details=details,
        )

    def get_recent_activity(
        self, actor: Employee, limit: int = 20
    ) -> List[Dict[str, Any]]:
        """Return recent audit logs (L&D Admin only)."""
        require_role(actor, [ROLE_LD_ADMIN])
        validate_positive_int(limit, "limit")
        return self._logger.get_recent_logs(limit=limit)

    def search_by_record_id(
        self, actor: Employee, record_id: str
    ) -> List[Dict[str, Any]]:
        """Search audit logs for a specific record ID (L&D Admin only)."""
        require_role(actor, [ROLE_LD_ADMIN])
        return self._logger.search_by_record_id(record_id)

    def search_by_date_range(
        self, actor: Employee, start_dt: datetime, end_dt: datetime
    ) -> List[Dict[str, Any]]:
        """Search audit logs between start_dt and end_dt inclusive (L&D Admin only)."""
        require_role(actor, [ROLE_LD_ADMIN])
        if start_dt > end_dt:
            raise ValidationException("Start date/time cannot be later than end date/time.")
        return self._logger.search_by_date_range(start_dt, end_dt)

    def filter_by_operation(
        self,
        actor: Employee,
        operation_name: Optional[str] = None,
        performed_by: Optional[str] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """Filter audit logs by operation name and/or performer (L&D Admin only)."""
        require_role(actor, [ROLE_LD_ADMIN])
        validate_positive_int(limit, "limit")
        return self._logger.filter_logs(
            operation_name=operation_name,
            performed_by=performed_by,
            limit=limit,
        )

    def get_operation_counts(self, actor: Employee) -> List[Dict[str, Any]]:
        """Return operation counts computed via MongoDB aggregation (L&D Admin only)."""
        require_role(actor, [ROLE_LD_ADMIN])
        return self._logger.count_operations()
