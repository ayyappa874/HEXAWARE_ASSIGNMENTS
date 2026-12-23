"""Abstract DAO interface for Employee and EmployeeSkill persistence."""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

import pyodbc

from entity.employee import Employee
from entity.employee_skill import EmployeeSkill


class IEmployeeDAO(ABC):
    """Contract for Employee and EmployeeSkill data access operations."""

    @abstractmethod
    def create(
        self, employee: Employee, cursor: Optional[pyodbc.Cursor] = None
    ) -> Employee:
        """Persist a new Employee record and return it with generated employee_id."""

    @abstractmethod
    def get_by_id(self, employee_id: int) -> Optional[Employee]:
        """Fetch an Employee by primary key ID, or None if not found."""

    @abstractmethod
    def get_by_code(self, employee_code: str) -> Optional[Employee]:
        """Fetch an Employee by unique EmployeeCode, or None if not found."""

    @abstractmethod
    def get_by_email(self, email: str) -> Optional[Employee]:
        """Fetch an Employee by unique email address, or None if not found."""

    @abstractmethod
    def get_all(self) -> List[Employee]:
        """Return all employees ordered by EmployeeCode."""

    @abstractmethod
    def get_by_manager(self, manager_id: int) -> List[Employee]:
        """Return employees reporting directly to manager_id."""

    @abstractmethod
    def get_profile_details(self, employee_id: int) -> Optional[Dict[str, Any]]:
        """Return employee details joined with assigned Role and Manager."""

    @abstractmethod
    def update(
        self, employee: Employee, cursor: Optional[pyodbc.Cursor] = None
    ) -> Employee:
        """Update an existing Employee record."""

    @abstractmethod
    def get_employee_skills(self, employee_id: int) -> List[Dict[str, Any]]:
        """Return all skills and current levels held by an employee."""

    @abstractmethod
    def get_employee_skill(
        self,
        employee_id: int,
        skill_id: int,
        cursor: Optional[pyodbc.Cursor] = None,
    ) -> Optional[EmployeeSkill]:
        """Fetch a single EmployeeSkill mapping, or None if the employee lacks it."""

    @abstractmethod
    def upsert_employee_skill(
        self,
        employee_skill: EmployeeSkill,
        cursor: Optional[pyodbc.Cursor] = None,
    ) -> EmployeeSkill:
        """Insert or update an employee's proficiency for a skill."""

    @abstractmethod
    def create_pending_request(
        self,
        employee: Employee,
        requested_by: str,
        cursor: Optional[pyodbc.Cursor] = None,
    ) -> Dict[str, Any]:
        """Insert a pending employee registration request awaiting admin approval."""

    @abstractmethod
    def get_pending_request_by_id(
        self, request_id: int, cursor: Optional[pyodbc.Cursor] = None
    ) -> Optional[Dict[str, Any]]:
        """Fetch a single pending employee request by RequestId."""

    @abstractmethod
    def get_pending_requests(self, status: str = "PENDING") -> List[Dict[str, Any]]:
        """List pending employee registration requests filtered by status."""

    @abstractmethod
    def has_pending_code_or_email(self, employee_code: str, email: str) -> bool:
        """Check whether a PENDING request already exists for EmployeeCode or Email."""

    @abstractmethod
    def update_pending_request_status(
        self,
        request_id: int,
        status: str,
        reviewer_id: int,
        cursor: Optional[pyodbc.Cursor] = None,
    ) -> Dict[str, Any]:
        """Update a pending employee request status to APPROVED or REJECTED."""
