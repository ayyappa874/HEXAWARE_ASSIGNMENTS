"""SQL Server DAO implementation for Employee and EmployeeSkill."""

from typing import Any, Dict, List, Optional

import pyodbc

from dao.implementations.base_dao import BaseSQLDAO
from dao.interfaces.employee_dao_interface import IEmployeeDAO
from entity.employee import Employee
from entity.employee_skill import EmployeeSkill


class EmployeeDAO(BaseSQLDAO, IEmployeeDAO):
    """Handles SQL Server persistence and join queries for Employee entities."""

    @staticmethod
    def _map_employee(row: pyodbc.Row) -> Employee:
        return Employee(
            employee_id=int(row.EmployeeId),
            employee_code=row.EmployeeCode,
            full_name=row.FullName,
            email=row.Email,
            password_hash=row.PasswordHash,
            user_role=row.UserRole,
            role_id=int(row.RoleId),
            manager_id=int(row.ManagerId) if row.ManagerId is not None else None,
            is_active=bool(row.IsActive),
            created_at=row.CreatedAt,
        )

    @staticmethod
    def _map_employee_skill(row: pyodbc.Row) -> EmployeeSkill:
        return EmployeeSkill(
            employee_skill_id=int(row.EmployeeSkillId),
            employee_id=int(row.EmployeeId),
            skill_id=int(row.SkillId),
            current_level=int(row.CurrentLevel),
            last_updated=row.LastUpdated,
        )

    def create(
        self, employee: Employee, cursor: Optional[pyodbc.Cursor] = None
    ) -> Employee:
        sql = """
            INSERT INTO dbo.Employee
                (EmployeeCode, FullName, Email, PasswordHash, UserRole, RoleId, ManagerId, IsActive)
            OUTPUT
                INSERTED.EmployeeId, INSERTED.EmployeeCode, INSERTED.FullName,
                INSERTED.Email, INSERTED.PasswordHash, INSERTED.UserRole,
                INSERTED.RoleId, INSERTED.ManagerId, INSERTED.IsActive, INSERTED.CreatedAt
            VALUES (?, ?, ?, ?, ?, ?, ?, ?);
        """
        params = (
            employee.employee_code,
            employee.full_name,
            employee.email,
            employee.password_hash,
            employee.user_role,
            employee.role_id,
            employee.manager_id,
            1 if employee.is_active else 0,
        )
        return self._execute_returning_one(sql, params, self._map_employee, cursor=cursor)

    def get_by_id(self, employee_id: int) -> Optional[Employee]:
        sql = """
            SELECT EmployeeId, EmployeeCode, FullName, Email, PasswordHash,
                   UserRole, RoleId, ManagerId, IsActive, CreatedAt
            FROM dbo.Employee
            WHERE EmployeeId = ?;
        """
        return self._fetch_one(sql, (employee_id,), self._map_employee)

    def get_by_code(self, employee_code: str) -> Optional[Employee]:
        sql = """
            SELECT EmployeeId, EmployeeCode, FullName, Email, PasswordHash,
                   UserRole, RoleId, ManagerId, IsActive, CreatedAt
            FROM dbo.Employee
            WHERE EmployeeCode = ?;
        """
        return self._fetch_one(sql, (employee_code.strip().upper(),), self._map_employee)

    def get_by_email(self, email: str) -> Optional[Employee]:
        sql = """
            SELECT EmployeeId, EmployeeCode, FullName, Email, PasswordHash,
                   UserRole, RoleId, ManagerId, IsActive, CreatedAt
            FROM dbo.Employee
            WHERE LOWER(Email) = LOWER(?);
        """
        return self._fetch_one(sql, (email.strip(),), self._map_employee)

    def get_all(self) -> List[Employee]:
        sql = """
            SELECT EmployeeId, EmployeeCode, FullName, Email, PasswordHash,
                   UserRole, RoleId, ManagerId, IsActive, CreatedAt
            FROM dbo.Employee
            ORDER BY EmployeeCode ASC;
        """
        return self._fetch_all(sql, (), self._map_employee)

    def get_by_manager(self, manager_id: int) -> List[Employee]:
        sql = """
            SELECT EmployeeId, EmployeeCode, FullName, Email, PasswordHash,
                   UserRole, RoleId, ManagerId, IsActive, CreatedAt
            FROM dbo.Employee
            WHERE ManagerId = ?
            ORDER BY EmployeeCode ASC;
        """
        return self._fetch_all(sql, (manager_id,), self._map_employee)

    def get_profile_details(self, employee_id: int) -> Optional[Dict[str, Any]]:
        sql = """
            SELECT
                e.EmployeeId AS employee_id,
                e.EmployeeCode AS employee_code,
                e.FullName AS full_name,
                e.Email AS email,
                e.UserRole AS user_role,
                e.RoleId AS role_id,
                r.RoleName AS role_name,
                e.ManagerId AS manager_id,
                mgr.EmployeeCode AS manager_code,
                mgr.FullName AS manager_name,
                e.IsActive AS is_active,
                e.CreatedAt AS created_at
            FROM dbo.Employee AS e
            INNER JOIN dbo.Role AS r
                ON e.RoleId = r.RoleId
            LEFT JOIN dbo.Employee AS mgr
                ON e.ManagerId = mgr.EmployeeId
            WHERE e.EmployeeId = ?;
        """
        rows = self._fetch_dicts(sql, (employee_id,))
        return rows[0] if rows else None

    def update(
        self, employee: Employee, cursor: Optional[pyodbc.Cursor] = None
    ) -> Employee:
        sql = """
            UPDATE dbo.Employee
            SET FullName = ?,
                Email = ?,
                UserRole = ?,
                RoleId = ?,
                ManagerId = ?,
                IsActive = ?
            OUTPUT
                INSERTED.EmployeeId, INSERTED.EmployeeCode, INSERTED.FullName,
                INSERTED.Email, INSERTED.PasswordHash, INSERTED.UserRole,
                INSERTED.RoleId, INSERTED.ManagerId, INSERTED.IsActive, INSERTED.CreatedAt
            WHERE EmployeeId = ?;
        """
        params = (
            employee.full_name,
            employee.email,
            employee.user_role,
            employee.role_id,
            employee.manager_id,
            1 if employee.is_active else 0,
            employee.employee_id,
        )
        return self._execute_returning_one(sql, params, self._map_employee, cursor=cursor)

    def get_employee_skills(self, employee_id: int) -> List[Dict[str, Any]]:
        sql = """
            SELECT
                es.EmployeeSkillId AS employee_skill_id,
                es.EmployeeId AS employee_id,
                s.SkillId AS skill_id,
                s.SkillName AS skill_name,
                s.Category AS category,
                es.CurrentLevel AS current_level,
                es.LastUpdated AS last_updated
            FROM dbo.EmployeeSkill AS es
            INNER JOIN dbo.Skill AS s
                ON es.SkillId = s.SkillId
            WHERE es.EmployeeId = ?
            ORDER BY s.SkillName ASC;
        """
        return self._fetch_dicts(sql, (employee_id,))

    def get_employee_skill(
        self,
        employee_id: int,
        skill_id: int,
        cursor: Optional[pyodbc.Cursor] = None,
    ) -> Optional[EmployeeSkill]:
        sql = """
            SELECT EmployeeSkillId, EmployeeId, SkillId, CurrentLevel, LastUpdated
            FROM dbo.EmployeeSkill
            WHERE EmployeeId = ? AND SkillId = ?;
        """
        return self._fetch_one(
            sql, (employee_id, skill_id), self._map_employee_skill, cursor=cursor
        )

    def upsert_employee_skill(
        self,
        employee_skill: EmployeeSkill,
        cursor: Optional[pyodbc.Cursor] = None,
    ) -> EmployeeSkill:
        existing = self.get_employee_skill(
            employee_skill.employee_id, employee_skill.skill_id, cursor=cursor
        )
        if existing is None:
            sql = """
                INSERT INTO dbo.EmployeeSkill (EmployeeId, SkillId, CurrentLevel, LastUpdated)
                OUTPUT INSERTED.EmployeeSkillId, INSERTED.EmployeeId, INSERTED.SkillId,
                       INSERTED.CurrentLevel, INSERTED.LastUpdated
                VALUES (?, ?, ?, SYSUTCDATETIME());
            """
            params = (
                employee_skill.employee_id,
                employee_skill.skill_id,
                employee_skill.current_level,
            )
            return self._execute_returning_one(
                sql, params, self._map_employee_skill, cursor=cursor
            )

        sql = """
            UPDATE dbo.EmployeeSkill
            SET CurrentLevel = ?,
                LastUpdated = SYSUTCDATETIME()
            OUTPUT INSERTED.EmployeeSkillId, INSERTED.EmployeeId, INSERTED.SkillId,
                   INSERTED.CurrentLevel, INSERTED.LastUpdated
            WHERE EmployeeId = ? AND SkillId = ?;
        """
        params = (
            employee_skill.current_level,
            employee_skill.employee_id,
            employee_skill.skill_id,
        )
        return self._execute_returning_one(
            sql, params, self._map_employee_skill, cursor=cursor
        )

    @staticmethod
    def _map_pending_request(row: pyodbc.Row) -> Dict[str, Any]:
        return {
            "request_id": int(row.RequestId),
            "employee_code": row.EmployeeCode,
            "full_name": row.FullName,
            "email": row.Email,
            "password_hash": row.PasswordHash,
            "user_role": row.UserRole,
            "role_id": int(row.RoleId),
            "manager_id": int(row.ManagerId) if row.ManagerId is not None else None,
            "status": row.Status,
            "requested_by": row.RequestedBy,
            "reviewed_by": int(row.ReviewedBy) if row.ReviewedBy is not None else None,
            "requested_at": row.RequestedAt,
            "reviewed_at": row.ReviewedAt,
        }

    def create_pending_request(
        self,
        employee: Employee,
        requested_by: str,
        cursor: Optional[pyodbc.Cursor] = None,
    ) -> Dict[str, Any]:
        sql = """
            INSERT INTO dbo.PendingEmployee
                (EmployeeCode, FullName, Email, PasswordHash, UserRole, RoleId, ManagerId, Status, RequestedBy)
            OUTPUT
                INSERTED.RequestId, INSERTED.EmployeeCode, INSERTED.FullName,
                INSERTED.Email, INSERTED.PasswordHash, INSERTED.UserRole,
                INSERTED.RoleId, INSERTED.ManagerId, INSERTED.Status,
                INSERTED.RequestedBy, INSERTED.ReviewedBy,
                INSERTED.RequestedAt, INSERTED.ReviewedAt
            VALUES (?, ?, ?, ?, ?, ?, ?, N'PENDING', ?);
        """
        params = (
            employee.employee_code,
            employee.full_name,
            employee.email,
            employee.password_hash,
            employee.user_role,
            employee.role_id,
            employee.manager_id,
            requested_by,
        )
        return self._execute_returning_one(
            sql, params, self._map_pending_request, cursor=cursor
        )

    def get_pending_request_by_id(
        self, request_id: int, cursor: Optional[pyodbc.Cursor] = None
    ) -> Optional[Dict[str, Any]]:
        sql = """
            SELECT RequestId, EmployeeCode, FullName, Email, PasswordHash,
                   UserRole, RoleId, ManagerId, Status, RequestedBy,
                   ReviewedBy, RequestedAt, ReviewedAt
            FROM dbo.PendingEmployee
            WHERE RequestId = ?;
        """
        return self._fetch_one(sql, (request_id,), self._map_pending_request, cursor=cursor)

    def get_pending_requests(self, status: str = "PENDING") -> List[Dict[str, Any]]:
        sql = """
            SELECT
                p.RequestId AS request_id,
                p.EmployeeCode AS employee_code,
                p.FullName AS full_name,
                p.Email AS email,
                p.UserRole AS user_role,
                p.RoleId AS role_id,
                r.RoleName AS role_name,
                p.ManagerId AS manager_id,
                p.Status AS status,
                p.RequestedBy AS requested_by,
                p.RequestedAt AS requested_at
            FROM dbo.PendingEmployee AS p
            INNER JOIN dbo.Role AS r
                ON p.RoleId = r.RoleId
            WHERE p.Status = ?
            ORDER BY p.RequestedAt ASC, p.RequestId ASC;
        """
        return self._fetch_dicts(sql, (status,))

    def has_pending_code_or_email(self, employee_code: str, email: str) -> bool:
        sql = """
            SELECT TOP 1 RequestId
            FROM dbo.PendingEmployee
            WHERE Status = N'PENDING'
              AND (EmployeeCode = ? OR LOWER(Email) = LOWER(?));
        """
        rows = self._fetch_dicts(sql, (employee_code.strip().upper(), email.strip()))
        return len(rows) > 0

    def update_pending_request_status(
        self,
        request_id: int,
        status: str,
        reviewer_id: int,
        cursor: Optional[pyodbc.Cursor] = None,
    ) -> Dict[str, Any]:
        sql = """
            UPDATE dbo.PendingEmployee
            SET Status = ?,
                ReviewedBy = ?,
                ReviewedAt = SYSUTCDATETIME()
            OUTPUT
                INSERTED.RequestId, INSERTED.EmployeeCode, INSERTED.FullName,
                INSERTED.Email, INSERTED.PasswordHash, INSERTED.UserRole,
                INSERTED.RoleId, INSERTED.ManagerId, INSERTED.Status,
                INSERTED.RequestedBy, INSERTED.ReviewedBy,
                INSERTED.RequestedAt, INSERTED.ReviewedAt
            WHERE RequestId = ?;
        """
        return self._execute_returning_one(
            sql, (status, reviewer_id, request_id), self._map_pending_request, cursor=cursor
        )
