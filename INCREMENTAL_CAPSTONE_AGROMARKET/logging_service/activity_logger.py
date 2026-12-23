"""Tamper-evident MongoDB audit logger with SHA-256 hash chaining."""

import hashlib
import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from pymongo import ASCENDING, DESCENDING
from pymongo.collection import Collection
from pymongo.errors import PyMongoError

from exception.base_exception import AgroMarketPlatformError
from util.mongo_connection import MongoConnectionManager
from util.validators import validate_non_empty_string

GENESIS_HASH = "0" * 64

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


def compute_entry_hash(
    prev_hash: str,
    operation_name: str,
    record_id: str,
    performed_by: str,
    timestamp_iso: str,
    details: Dict[str, Any],
) -> str:
    """Compute deterministic SHA-256 digest binding an audit document to its predecessor."""
    canonical = json.dumps(
        {
            "prev_hash": prev_hash,
            "operation_name": operation_name,
            "record_id": record_id,
            "performed_by": performed_by,
            "timestamp": timestamp_iso,
            "details": details,
        },
        sort_keys=True,
        default=str,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class ActivityLogger:
    """Persists, queries, and hash-verifies BSON audit documents in MongoDB."""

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

    def _latest_entry_hash(self, col: Collection) -> str:
        """Retrieve entry_hash of the most recent hash-chained audit record."""
        docs = list(col.find({"entry_hash": {"$exists": True}}).sort("chain_seq", DESCENDING).limit(1))
        if docs and docs[0].get("entry_hash"):
            return str(docs[0]["entry_hash"])
        return GENESIS_HASH

    def _next_chain_seq(self, col: Collection) -> int:
        docs = list(col.find({"chain_seq": {"$exists": True}}).sort("chain_seq", DESCENDING).limit(1))
        if docs and isinstance(docs[0].get("chain_seq"), int):
            return docs[0]["chain_seq"] + 1
        return 1

    def log_activity(
        self,
        operation_name: str,
        record_id: str,
        performed_by: str,
        details: Optional[Dict[str, Any]] = None,
        timestamp: Optional[datetime] = None,
    ) -> str:
        """Insert a tamper-evident BSON activity document linked via SHA-256 hash chain."""
        clean_op = validate_non_empty_string(operation_name, "operation_name", max_length=80).upper()
        clean_record = validate_non_empty_string(str(record_id), "record_id", max_length=80)
        clean_actor = validate_non_empty_string(str(performed_by), "performed_by", max_length=80)
        event_time = timestamp or datetime.now(timezone.utc)
        if event_time.tzinfo is None:
            event_time = event_time.replace(tzinfo=timezone.utc)
        event_time = event_time.replace(microsecond=(event_time.microsecond // 1000) * 1000)
        clean_details = _sanitize_details(details)

        try:
            col = self._get_collection()
            prev_hash = self._latest_entry_hash(col)
            chain_seq = self._next_chain_seq(col)
            ts_iso = event_time.isoformat()
            entry_hash = compute_entry_hash(
                prev_hash=prev_hash,
                operation_name=clean_op,
                record_id=clean_record,
                performed_by=clean_actor,
                timestamp_iso=ts_iso,
                details=clean_details,
            )

            document: Dict[str, Any] = {
                "operation_name": clean_op,
                "record_id": clean_record,
                "performed_by": clean_actor,
                "timestamp": event_time,
                "timestamp_iso": ts_iso,
                "details": clean_details,
                "chain_seq": chain_seq,
                "prev_hash": prev_hash,
                "entry_hash": entry_hash,
            }
            result = col.insert_one(document)
            return str(result.inserted_id)
        except PyMongoError as exc:
            raise AgroMarketPlatformError(
                f"Failed to write audit log '{clean_op}' to MongoDB: {exc}",
                error_code="AUDIT_LOG_ERROR",
            ) from exc

    def find_logs(
        self,
        record_id: Optional[str] = None,
        operation_name: Optional[str] = None,
        performed_by: Optional[str] = None,
        start_utc: Optional[datetime] = None,
        end_utc: Optional[datetime] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """Query audit documents sorted newest-first."""
        query: Dict[str, Any] = {}
        if record_id:
            query["record_id"] = record_id.strip()
        if operation_name:
            query["operation_name"] = operation_name.strip().upper()
        if performed_by:
            query["performed_by"] = performed_by.strip()
        if start_utc or end_utc:
            date_filter: Dict[str, datetime] = {}
            if start_utc:
                date_filter["$gte"] = start_utc if start_utc.tzinfo else start_utc.replace(tzinfo=timezone.utc)
            if end_utc:
                date_filter["$lte"] = end_utc if end_utc.tzinfo else end_utc.replace(tzinfo=timezone.utc)
            query["timestamp"] = date_filter

        try:
            col = self._get_collection()
            cursor = col.find(query).sort("timestamp", DESCENDING).limit(max(1, min(limit, 500)))
            docs: List[Dict[str, Any]] = []
            for doc in cursor:
                doc["_id"] = str(doc["_id"])
                docs.append(doc)
            return docs
        except PyMongoError as exc:
            raise AgroMarketPlatformError(
                f"Failed to query audit logs from MongoDB: {exc}",
                error_code="AUDIT_LOG_ERROR",
            ) from exc

    def count_by_operation(self) -> List[Dict[str, Any]]:
        """Aggregate activity counts grouped by operation_name."""
        pipeline = [
            {"$group": {"_id": "$operation_name", "count": {"$sum": 1}}},
            {"$project": {"_id": 0, "operation_name": "$_id", "count": 1}},
            {"$sort": {"count": -1, "operation_name": 1}},
        ]
        try:
            col = self._get_collection()
            return list(col.aggregate(pipeline))
        except PyMongoError as exc:
            raise AgroMarketPlatformError(
                f"Failed to aggregate MongoDB audit counts: {exc}",
                error_code="AUDIT_LOG_ERROR",
            ) from exc

    def verify_chain(self) -> Dict[str, Any]:
        """Recompute SHA-256 chain over all chained records to detect tampering."""
        try:
            col = self._get_collection()
            legacy_count = len(list(col.find({"entry_hash": {"$exists": False}}).limit(500)))
            chained = list(col.find({"entry_hash": {"$exists": True}}).sort("chain_seq", ASCENDING))

            expected_prev = GENESIS_HASH
            for doc in chained:
                actual_prev = str(doc.get("prev_hash", ""))
                if actual_prev != expected_prev:
                    return {
                        "valid": False,
                        "checked_entries": len(chained),
                        "legacy_unchained_entries": legacy_count,
                        "tampered_record_id": doc.get("record_id"),
                        "tampered_chain_seq": doc.get("chain_seq"),
                        "reason": "Broken prev_hash link detected (entry deleted or reordered).",
                    }

                ts_iso = doc.get("timestamp_iso")
                if not ts_iso:
                    ts = doc.get("timestamp")
                    ts_iso = ts.isoformat() if hasattr(ts, "isoformat") else str(ts)

                recomputed = compute_entry_hash(
                    prev_hash=actual_prev,
                    operation_name=str(doc.get("operation_name", "")),
                    record_id=str(doc.get("record_id", "")),
                    performed_by=str(doc.get("performed_by", "")),
                    timestamp_iso=ts_iso,
                    details=doc.get("details") or {},
                )
                if recomputed != doc.get("entry_hash"):
                    return {
                        "valid": False,
                        "checked_entries": len(chained),
                        "legacy_unchained_entries": legacy_count,
                        "tampered_record_id": doc.get("record_id"),
                        "tampered_chain_seq": doc.get("chain_seq"),
                        "reason": "entry_hash mismatch detected (document payload was modified).",
                    }
                expected_prev = recomputed

            return {
                "valid": True,
                "checked_entries": len(chained),
                "legacy_unchained_entries": legacy_count,
                "head_hash": expected_prev if chained else GENESIS_HASH,
                "reason": "All hash-chained audit records verified intact.",
            }
        except PyMongoError as exc:
            raise AgroMarketPlatformError(
                f"Failed to verify audit hash chain: {exc}",
                error_code="AUDIT_LOG_ERROR",
            ) from exc
