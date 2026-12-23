"""Shared SQL execution helpers for concrete SQL Server DAO classes."""

from typing import Any, Callable, List, Optional, Sequence, TypeVar

import pyodbc

from exception.base_exception import AgroMarketPlatformError
from exception.domain_exceptions import BusinessRuleException, DuplicateRecordException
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
        if cursor is not None:
            try:
                cursor.execute(sql, params)
                row = cursor.fetchone()
                if row is None:
                    raise AgroMarketPlatformError(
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
                    raise AgroMarketPlatformError(
                        "Database write completed but returned no row.",
                        error_code="SQL_WRITE_ERROR",
                    )
                return mapper(row)
            except pyodbc.Error as exc:
                raise self._translate_sql_error(exc) from exc

    def _execute_rowcount(
        self,
        sql: str,
        params: Sequence[Any],
        cursor: Optional[pyodbc.Cursor] = None,
    ) -> int:
        if cursor is not None:
            try:
                cursor.execute(sql, params)
                return int(cursor.rowcount)
            except pyodbc.Error as exc:
                raise self._translate_sql_error(exc) from exc

        with self._db_manager.transaction() as (_, cur):
            try:
                cur.execute(sql, params)
                return int(cur.rowcount)
            except pyodbc.Error as exc:
                raise self._translate_sql_error(exc) from exc

    def _fetch_dicts(
        self,
        sql: str,
        params: Sequence[Any] = (),
        cursor: Optional[pyodbc.Cursor] = None,
    ) -> List[dict]:
        def to_dicts(cur: pyodbc.Cursor) -> List[dict]:
            columns = [col[0] for col in cur.description]
            return [dict(zip(columns, row)) for row in cur.fetchall()]

        if cursor is not None:
            try:
                cursor.execute(sql, params)
                return to_dicts(cursor)
            except pyodbc.Error as exc:
                raise self._translate_sql_error(exc) from exc

        with self._db_manager.get_connection() as conn:
            cur = conn.cursor()
            try:
                cur.execute(sql, params)
                return to_dicts(cur)
            except pyodbc.Error as exc:
                raise self._translate_sql_error(exc) from exc
            finally:
                cur.close()

    @staticmethod
    def _translate_sql_error(exc: pyodbc.Error) -> AgroMarketPlatformError:
        sql_state = exc.args[0] if exc.args else ""
        msg = str(exc)
        if sql_state == "23000":
            if "UNIQUE KEY" in msg.upper() or "DUPLICATE" in msg.upper() or "2627" in msg or "2601" in msg:
                return DuplicateRecordException(f"Duplicate record violates unique constraint: {exc}")
            return BusinessRuleException(
                f"Database constraint violation: {exc}",
                error_code="DB_CONSTRAINT_VIOLATION",
            )
        return AgroMarketPlatformError(
            f"SQL Server database error: {exc}",
            error_code="SQL_EXECUTION_ERROR",
        )
