"""Shared SQL execution helpers for concrete SQL Server DAO classes."""

from typing import Any, Callable, List, Optional, Sequence, TypeVar

import pyodbc

from exception.base_exception import SkillGapPlatformError
from exception.business_rule_exception import BusinessRuleException
from util.db_connection import SQLServerConnectionManager

T = TypeVar("T")


class BaseSQLDAO:
    """Provides parameterized query execution and transaction-cursor handling."""

    def __init__(self, db_manager: SQLServerConnectionManager) -> None:
        self._db_manager = db_manager

    def _fetch_one(
        self,
        sql: str,
        params: Sequence[Any],
        mapper: Callable[[pyodbc.Row], T],
        cursor: Optional[pyodbc.Cursor] = None,
    ) -> Optional[T]:
        """Execute a SELECT query and map at most one row."""
        if cursor is not None:
            try:
                cursor.execute(sql, params)
                row = cursor.fetchone()
                return mapper(row) if row is not None else None
            except pyodbc.Error as exc:
                raise self._translate_sql_error(exc) from exc

        with self._db_manager.get_connection() as conn:
            cur = conn.cursor()
            try:
                cur.execute(sql, params)
                row = cur.fetchone()
                return mapper(row) if row is not None else None
            except pyodbc.Error as exc:
                raise self._translate_sql_error(exc) from exc
            finally:
                cur.close()

    def _fetch_all(
        self,
        sql: str,
        params: Sequence[Any],
        mapper: Callable[[pyodbc.Row], T],
        cursor: Optional[pyodbc.Cursor] = None,
    ) -> List[T]:
        """Execute a SELECT query and map all returned rows."""
        if cursor is not None:
            try:
                cursor.execute(sql, params)
                return [mapper(row) for row in cursor.fetchall()]
            except pyodbc.Error as exc:
                raise self._translate_sql_error(exc) from exc

        with self._db_manager.get_connection() as conn:
            cur = conn.cursor()
            try:
                cur.execute(sql, params)
                return [mapper(row) for row in cur.fetchall()]
            except pyodbc.Error as exc:
                raise self._translate_sql_error(exc) from exc
            finally:
                cur.close()

    def _execute_returning_one(
        self,
        sql: str,
        params: Sequence[Any],
        mapper: Callable[[pyodbc.Row], T],
        cursor: Optional[pyodbc.Cursor] = None,
    ) -> T:
        """Execute an INSERT/UPDATE with OUTPUT INSERTED.* and map the resulting row."""
        if cursor is not None:
            try:
                cursor.execute(sql, params)
                row = cursor.fetchone()
                if row is None:
                    raise SkillGapPlatformError(
                        "Database write completed but returned no row.",
                        error_code="SQL_WRITE_ERROR",
                    )
                return mapper(row)
            except pyodbc.Error as exc:
                raise self._translate_sql_error(exc) from exc

        with self._db_manager.transaction() as (_, cur):
            try:
                cur.execute(sql, params)
                row = cur.fetchone()
                if row is None:
                    raise SkillGapPlatformError(
                        "Database write completed but returned no row.",
                        error_code="SQL_WRITE_ERROR",
                    )
                return mapper(row)
            except pyodbc.Error as exc:
                raise self._translate_sql_error(exc) from exc

    @staticmethod
    def _rows_to_dicts(cursor: pyodbc.Cursor, rows: Sequence[pyodbc.Row]) -> List[dict]:
        """Convert pyodbc rows into a list of dictionaries keyed by column names."""
        columns = [col[0] for col in cursor.description]
        return [dict(zip(columns, row)) for row in rows]

    def _fetch_dicts(
        self,
        sql: str,
        params: Sequence[Any] = (),
        cursor: Optional[pyodbc.Cursor] = None,
    ) -> List[dict]:
        """Execute a SELECT query and return rows as dictionaries."""
        if cursor is not None:
            try:
                cursor.execute(sql, params)
                return self._rows_to_dicts(cursor, cursor.fetchall())
            except pyodbc.Error as exc:
                raise self._translate_sql_error(exc) from exc

        with self._db_manager.get_connection() as conn:
            cur = conn.cursor()
            try:
                cur.execute(sql, params)
                return self._rows_to_dicts(cur, cur.fetchall())
            except pyodbc.Error as exc:
                raise self._translate_sql_error(exc) from exc
            finally:
                cur.close()

    @staticmethod
    def _translate_sql_error(exc: pyodbc.Error) -> SkillGapPlatformError:
        """Convert pyodbc IntegrityError / operational errors into domain-friendly errors."""
        sql_state = exc.args[0] if exc.args else ""
        if sql_state == "23000":
            return BusinessRuleException(
                f"Database constraint violation: {exc}",
                error_code="DB_CONSTRAINT_VIOLATION",
            )
        return SkillGapPlatformError(
            f"SQL Server database error: {exc}",
            error_code="SQL_EXECUTION_ERROR",
        )
