"""SQL Server connection and transaction context manager using pyodbc."""

from contextlib import contextmanager
from typing import Iterator, Optional, Tuple

import pyodbc

from exception.base_exception import SkillGapPlatformError
from util.config import DatabaseConfig


class SQLServerConnectionManager:
    """Manages pyodbc connections and explicit transaction boundaries for SQL Server."""

    def __init__(self, config: Optional[DatabaseConfig] = None) -> None:
        self._config = config or DatabaseConfig.from_env()

    @property
    def database_name(self) -> str:
        return self._config.sql_database

    def create_connection(self, autocommit: bool = False) -> pyodbc.Connection:
        """Open a new pyodbc connection to the configured SQL Server database."""
        conn_str = self._config.build_odbc_connection_string()
        try:
            return pyodbc.connect(conn_str, autocommit=autocommit, timeout=10)
        except pyodbc.Error as exc:
            # Never expose raw connection strings or passwords in exceptions
            raise SkillGapPlatformError(
                f"Failed to connect to SQL Server database '{self._config.sql_database}' "
                f"on server '{self._config.sql_server}': {exc}",
                error_code="SQL_CONNECTION_ERROR",
            ) from exc

    @contextmanager
    def get_connection(self) -> Iterator[pyodbc.Connection]:
        """Yield a read/autocommit-off connection and ensure closure on exit."""
        conn = self.create_connection(autocommit=False)
        try:
            yield conn
        finally:
            conn.close()

    @contextmanager
    def transaction(
        self, isolation_level: Optional[str] = None
    ) -> Iterator[Tuple[pyodbc.Connection, pyodbc.Cursor]]:
        """Yield (connection, cursor) inside an explicit SQL transaction.

        Commits automatically when the block completes normally; rolls back
        every change if any exception occurs.
        """
        conn = self.create_connection(autocommit=False)
        cursor = conn.cursor()
        try:
            if isolation_level:
                cursor.execute(f"SET TRANSACTION ISOLATION LEVEL {isolation_level};")
            yield conn, cursor
            conn.commit()
        except Exception:
            try:
                conn.rollback()
            except pyodbc.Error:
                pass
            raise
        finally:
            try:
                cursor.close()
            finally:
                conn.close()

    def test_connection(self) -> str:
        """Verify database reachability and return the active database name."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute("SELECT DB_NAME();")
                row = cursor.fetchone()
                return str(row[0]) if row else self._config.sql_database
            finally:
                cursor.close()
