"""SQL Server DAO implementation for Enrolment and FIFO waitlist queries."""

from datetime import datetime
from typing import Any, Dict, List, Optional

import pyodbc

from dao.implementations.base_dao import BaseSQLDAO
from dao.interfaces.enrolment_dao_interface import IEnrolmentDAO
from entity.enrolment import Enrolment
from util.constants import STATUS_ENROLLED, STATUS_WAITLISTED


class EnrolmentDAO(BaseSQLDAO, IEnrolmentDAO):
    """Handles SQL Server persistence and transactional queries for Enrolment."""

    @staticmethod
    def _map_enrolment(row: pyodbc.Row) -> Enrolment:
        return Enrolment(
            enrolment_id=int(row.EnrolmentId),
            employee_id=int(row.EmployeeId),
            course_id=int(row.CourseId),
            status=row.Status,
            enrolled_at=row.EnrolledAt,
            completed_at=row.CompletedAt,
            updated_at=row.UpdatedAt,
        )

    def create(
        self, enrolment: Enrolment, cursor: Optional[pyodbc.Cursor] = None
    ) -> Enrolment:
        sql = """
            INSERT INTO dbo.Enrolment (EmployeeId, CourseId, Status)
            OUTPUT INSERTED.EnrolmentId, INSERTED.EmployeeId, INSERTED.CourseId,
                   INSERTED.Status, INSERTED.EnrolledAt, INSERTED.CompletedAt, INSERTED.UpdatedAt
            VALUES (?, ?, ?);
        """
        return self._execute_returning_one(
            sql,
            (enrolment.employee_id, enrolment.course_id, enrolment.status),
            self._map_enrolment,
            cursor=cursor,
        )

    def get_by_id(
        self, enrolment_id: int, cursor: Optional[pyodbc.Cursor] = None
    ) -> Optional[Enrolment]:
        sql = """
            SELECT EnrolmentId, EmployeeId, CourseId, Status,
                   EnrolledAt, CompletedAt, UpdatedAt
            FROM dbo.Enrolment
            WHERE EnrolmentId = ?;
        """
        return self._fetch_one(sql, (enrolment_id,), self._map_enrolment, cursor=cursor)

    def get_by_employee_and_course(
        self,
        employee_id: int,
        course_id: int,
        cursor: Optional[pyodbc.Cursor] = None,
    ) -> Optional[Enrolment]:
        sql = """
            SELECT EnrolmentId, EmployeeId, CourseId, Status,
                   EnrolledAt, CompletedAt, UpdatedAt
            FROM dbo.Enrolment
            WHERE EmployeeId = ? AND CourseId = ?;
        """
        return self._fetch_one(
            sql, (employee_id, course_id), self._map_enrolment, cursor=cursor
        )

    def get_by_employee(self, employee_id: int) -> List[Dict[str, Any]]:
        sql = """
            SELECT
                en.EnrolmentId AS enrolment_id,
                en.EmployeeId AS employee_id,
                en.CourseId AS course_id,
                c.CourseCode AS course_code,
                c.Title AS course_title,
                en.Status AS status,
                en.EnrolledAt AS enrolled_at,
                en.CompletedAt AS completed_at,
                en.UpdatedAt AS updated_at
            FROM dbo.Enrolment AS en
            INNER JOIN dbo.Course AS c
                ON en.CourseId = c.CourseId
            WHERE en.EmployeeId = ?
            ORDER BY en.EnrolledAt DESC;
        """
        return self._fetch_dicts(sql, (employee_id,))

    def get_by_course(self, course_id: int) -> List[Dict[str, Any]]:
        sql = """
            SELECT
                en.EnrolmentId AS enrolment_id,
                en.EmployeeId AS employee_id,
                emp.EmployeeCode AS employee_code,
                emp.FullName AS employee_name,
                en.CourseId AS course_id,
                en.Status AS status,
                en.EnrolledAt AS enrolled_at,
                en.CompletedAt AS completed_at
            FROM dbo.Enrolment AS en
            INNER JOIN dbo.Employee AS emp
                ON en.EmployeeId = emp.EmployeeId
            WHERE en.CourseId = ?
            ORDER BY en.EnrolledAt ASC, en.EnrolmentId ASC;
        """
        return self._fetch_dicts(sql, (course_id,))

    def get_waitlisted_by_course(
        self, course_id: Optional[int] = None, cursor: Optional[pyodbc.Cursor] = None
    ) -> List[Dict[str, Any]]:
        filter_clause = "AND en.CourseId = ?" if course_id is not None else ""
        params = (STATUS_WAITLISTED, course_id) if course_id is not None else (STATUS_WAITLISTED,)
        sql = f"""
            SELECT
                en.EnrolmentId AS enrolment_id,
                en.CourseId AS course_id,
                c.CourseCode AS course_code,
                c.Title AS course_title,
                en.EmployeeId AS employee_id,
                emp.EmployeeCode AS employee_code,
                emp.FullName AS employee_name,
                en.EnrolledAt AS enrolled_at,
                ROW_NUMBER() OVER (
                    PARTITION BY en.CourseId
                    ORDER BY en.EnrolledAt ASC, en.EnrolmentId ASC
                ) AS waitlist_position
            FROM dbo.Enrolment AS en
            INNER JOIN dbo.Employee AS emp
                ON en.EmployeeId = emp.EmployeeId
            INNER JOIN dbo.Course AS c
                ON en.CourseId = c.CourseId
            WHERE en.Status = ?
              {filter_clause}
            ORDER BY c.CourseCode ASC, waitlist_position ASC;
        """
        return self._fetch_dicts(sql, params, cursor=cursor)

    def get_earliest_waitlisted(
        self, course_id: int, cursor: Optional[pyodbc.Cursor] = None
    ) -> Optional[Enrolment]:
        lock_hint = "WITH (UPDLOCK, HOLDLOCK)" if cursor is not None else ""
        sql = f"""
            SELECT TOP 1
                EnrolmentId, EmployeeId, CourseId, Status,
                EnrolledAt, CompletedAt, UpdatedAt
            FROM dbo.Enrolment {lock_hint}
            WHERE CourseId = ? AND Status = ?
            ORDER BY EnrolledAt ASC, EnrolmentId ASC;
        """
        return self._fetch_one(
            sql, (course_id, STATUS_WAITLISTED), self._map_enrolment, cursor=cursor
        )

    def count_active_enrolled(
        self,
        course_id: int,
        cursor: Optional[pyodbc.Cursor] = None,
        lock_for_update: bool = False,
    ) -> int:
        lock_hint = "WITH (UPDLOCK, HOLDLOCK)" if lock_for_update else ""
        sql = f"""
            SELECT COUNT(*) AS active_count
            FROM dbo.Enrolment {lock_hint}
            WHERE CourseId = ? AND Status = ?;
        """
        rows = self._fetch_dicts(sql, (course_id, STATUS_ENROLLED), cursor=cursor)
        return int(rows[0]["active_count"]) if rows else 0

    def update_status(
        self,
        enrolment_id: int,
        new_status: str,
        completed_at: Optional[datetime] = None,
        cursor: Optional[pyodbc.Cursor] = None,
    ) -> Enrolment:
        sql = """
            UPDATE dbo.Enrolment
            SET Status = ?,
                CompletedAt = ?,
                UpdatedAt = SYSUTCDATETIME()
            OUTPUT INSERTED.EnrolmentId, INSERTED.EmployeeId, INSERTED.CourseId,
                   INSERTED.Status, INSERTED.EnrolledAt, INSERTED.CompletedAt, INSERTED.UpdatedAt
            WHERE EnrolmentId = ?;
        """
        return self._execute_returning_one(
            sql, (new_status, completed_at, enrolment_id), self._map_enrolment, cursor=cursor
        )

    def get_team_learning_progress(self, manager_id: int) -> List[Dict[str, Any]]:
        sql = """
            SELECT
                emp.EmployeeId AS employee_id,
                emp.EmployeeCode AS employee_code,
                emp.FullName AS employee_name,
                c.CourseCode AS course_code,
                c.Title AS course_title,
                ISNULL(en.Status, N'NOT_ENROLLED') AS status,
                en.EnrolledAt AS enrolled_at,
                en.CompletedAt AS completed_at
            FROM dbo.Employee AS emp
            LEFT JOIN dbo.Enrolment AS en
                ON emp.EmployeeId = en.EmployeeId
            LEFT JOIN dbo.Course AS c
                ON en.CourseId = c.CourseId
            WHERE emp.ManagerId = ?
            ORDER BY emp.EmployeeCode ASC, c.CourseCode ASC;
        """
        return self._fetch_dicts(sql, (manager_id,))
