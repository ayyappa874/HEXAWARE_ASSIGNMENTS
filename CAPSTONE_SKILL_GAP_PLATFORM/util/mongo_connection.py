"""MongoDB connection manager using PyMongo for SkillGapAuditDB."""

from typing import Optional

from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.collection import Collection
from pymongo.database import Database
from pymongo.errors import PyMongoError

from exception.base_exception import SkillGapPlatformError
from util.config import DatabaseConfig


class MongoConnectionManager:
    """Manages PyMongo client lifecycle, collection access, and audit indexes."""

    DEFAULT_COLLECTION = "activity_logs"

    def __init__(
        self,
        config: Optional[DatabaseConfig] = None,
        server_selection_timeout_ms: int = 3000,
    ) -> None:
        self._config = config or DatabaseConfig.from_env()
        self._timeout_ms = server_selection_timeout_ms
        self._client: Optional[MongoClient] = None

    @property
    def database_name(self) -> str:
        return self._config.mongo_database

    def get_client(self) -> MongoClient:
        """Return a lazily initialized MongoClient."""
        if self._client is None:
            self._client = MongoClient(
                self._config.mongo_uri,
                serverSelectionTimeoutMS=self._timeout_ms,
                tz_aware=True,
            )
        return self._client

    def get_database(self) -> Database:
        """Return the configured MongoDB audit database."""
        return self.get_client()[self._config.mongo_database]

    def get_collection(self, collection_name: str = DEFAULT_COLLECTION) -> Collection:
        """Return the target MongoDB collection (defaults to activity_logs)."""
        return self.get_database()[collection_name]

    def ensure_indexes(self, collection_name: str = DEFAULT_COLLECTION) -> None:
        """Create indexes on record_id, timestamp, operation_name, and performed_by."""
        try:
            col = self.get_collection(collection_name)
            col.create_index([("record_id", ASCENDING)], name="idx_record_id")
            col.create_index([("timestamp", DESCENDING)], name="idx_timestamp_desc")
            col.create_index([("operation_name", ASCENDING)], name="idx_operation_name")
            col.create_index([("performed_by", ASCENDING)], name="idx_performed_by")
        except PyMongoError as exc:
            raise SkillGapPlatformError(
                f"Failed to initialize MongoDB indexes on '{self._config.mongo_database}': {exc}",
                error_code="MONGO_INDEX_ERROR",
            ) from exc

    def test_connection(self) -> bool:
        """Ping the MongoDB server and raise SkillGapPlatformError if unavailable."""
        try:
            self.get_client().admin.command("ping")
            return True
        except PyMongoError as exc:
            raise SkillGapPlatformError(
                f"Failed to connect to MongoDB database '{self._config.mongo_database}': {exc}",
                error_code="MONGO_CONNECTION_ERROR",
            ) from exc

    def close(self) -> None:
        """Close the underlying MongoClient if open."""
        if self._client is not None:
            self._client.close()
            self._client = None
