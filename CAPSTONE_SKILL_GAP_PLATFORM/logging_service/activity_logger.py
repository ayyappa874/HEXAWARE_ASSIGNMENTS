"""Low-level MongoDB audit logger writing and querying SkillGapAuditDB.activity_logs."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from pymongo import DESCENDING
from pymongo.collection import Collection
from pymongo.errors import PyMongoError

from exception.base_exception import SkillGapPlatformError
from util.mongo_connection import MongoConnectionManager
from util.validators import validate_non_empty_string

_SENSITIVE_DETAIL_KEYS = frozenset({
    "password",
    "password_hash",
    "plain_password",
    "pwd",
    "secret",
    "token",
    "mongo_uri",
})


def _sanitize_details(details: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Strip any sensitive credential keys before writing to MongoDB."""
    if not details:
        return {}
    sanitized: Dict[str, Any] = {}
    for key, value in details.items():
        if str(key).lower() in _SENSITIVE_DETAIL_KEYS:
            continue
        if isinstance(value, dict):
            sanitized[key] = _sanitize_details(value)
        else:
            sanitized[key] = value
    return sanitized


class ActivityLogger:
    """Persists and queries BSON audit documents in MongoDB."""

    def __init__(
        self,
        mongo_manager: Optional[MongoConnectionManager] = None,
        collection: Optional[Collection] = None,
    ) -> None:
        if collection is not None:
            self._collection: Optional[Collection] = collection
            self._mongo_manager: Optional[MongoConnectionManager] = mongo_manager
            self._indexes_initialized = True
        else:
            self._mongo_manager = mongo_manager or MongoConnectionManager()
            self._collection = None
            self._indexes_initialized = False

    def _get_collection(self) -> Collection:
        if self._collection is not None:
            return self._collection
        assert self._mongo_manager is not None
        if not self._indexes_initialized:
            self._mongo_manager.ensure_indexes()
            self._indexes_initialized = True
        return self._mongo_manager.get_collection()

    def log_activity(
        self,
        operation_name: str,
        record_id: str,
        performed_by: str,
        details: Optional[Dict[str, Any]] = None,
        timestamp: Optional[datetime] = None,
    ) -> str:
        """Insert a BSON activity document and return its string ObjectId."""
        clean_op = validate_non_empty_string(operation_name, "operation_name", 80).upper()
        clean_record = validate_non_empty_string(str(record_id), "record_id", 80)
        clean_actor = validate_non_empty_string(str(performed_by), "performed_by", 80)
        event_time = timestamp or datetime.now(timezone.utc)
        if event_time.tzinfo is None:
            event_time = event_time.replace(tzinfo=timezone.utc)

        document: Dict[str, Any] = {
            "operation_name": clean_op,
            "record_id": clean_record,
            "performed_by": clean_actor,
            "timestamp": event_time,
            "details": _sanitize_details(details),
        }

        try:
            result = self._get_collection().insert_one(document)
            return str(result.inserted_id)
        except PyMongoError as exc:
            raise SkillGapPlatformError(
                f"Audit logging failed for operation '{clean_op}' ({clean_record}): {exc}",
                error_code="AUDIT_LOG_ERROR",
            ) from exc

    def get_recent_logs(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Return the most recent activity log documents."""
        try:
            cursor = (
                self._get_collection()
                .find({})
                .sort("timestamp", DESCENDING)
                .limit(limit)
            )
            return list(cursor)
        except PyMongoError as exc:
            raise SkillGapPlatformError(
                f"Failed to retrieve recent activity logs: {exc}",
                error_code="AUDIT_QUERY_ERROR",
            ) from exc

    def search_by_record_id(self, record_id: str) -> List[Dict[str, Any]]:
        """Return all activity logs matching a specific record_id."""
        clean_record = validate_non_empty_string(record_id, "record_id", 80)
        try:
            cursor = (
                self._get_collection()
                .find({"record_id": clean_record})
                .sort("timestamp", DESCENDING)
            )
            return list(cursor)
        except PyMongoError as exc:
            raise SkillGapPlatformError(
                f"Failed to search activity logs by record_id '{clean_record}': {exc}",
                error_code="AUDIT_QUERY_ERROR",
            ) from exc

    def search_by_date_range(
        self, start_dt: datetime, end_dt: datetime
    ) -> List[Dict[str, Any]]:
        """Return activity logs whose BSON timestamp falls within [start_dt, end_dt]."""
        start_utc = (
            start_dt.replace(tzinfo=timezone.utc)
            if start_dt.tzinfo is None
            else start_dt
        )
        end_utc = (
            end_dt.replace(tzinfo=timezone.utc) if end_dt.tzinfo is None else end_dt
        )
        try:
            cursor = (
                self._get_collection()
                .find({"timestamp": {"$gte": start_utc, "$lte": end_utc}})
                .sort("timestamp", DESCENDING)
            )
            return list(cursor)
        except PyMongoError as exc:
            raise SkillGapPlatformError(
                f"Failed to search activity logs by date range: {exc}",
                error_code="AUDIT_QUERY_ERROR",
            ) from exc

    def filter_logs(
        self,
        operation_name: Optional[str] = None,
        performed_by: Optional[str] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """Filter activity logs by operation_name and/or performed_by."""
        query: Dict[str, Any] = {}
        if operation_name and operation_name.strip():
            query["operation_name"] = operation_name.strip().upper()
        if performed_by and performed_by.strip():
            query["performed_by"] = performed_by.strip().upper()

        try:
            cursor = (
                self._get_collection()
                .find(query)
                .sort("timestamp", DESCENDING)
                .limit(limit)
            )
            return list(cursor)
        except PyMongoError as exc:
            raise SkillGapPlatformError(
                f"Failed to filter activity logs: {exc}",
                error_code="AUDIT_QUERY_ERROR",
            ) from exc

    def count_operations(self) -> List[Dict[str, Any]]:
        """Aggregate and count documents grouped by operation_name."""
        pipeline = [
            {"$group": {"_id": "$operation_name", "count": {"$sum": 1}}},
            {"$project": {"_id": 0, "operation_name": "$_id", "count": 1}},
            {"$sort": {"count": -1, "operation_name": 1}},
        ]
        try:
            return list(self._get_collection().aggregate(pipeline))
        except PyMongoError as exc:
            raise SkillGapPlatformError(
                f"Failed to aggregate operation counts: {exc}",
                error_code="AUDIT_AGGREGATION_ERROR",
            ) from exc
