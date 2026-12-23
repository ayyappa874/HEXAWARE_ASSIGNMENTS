"""Abstract DAO interface for Enrolment persistence and waitlist queries."""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, List, Optional

import pyodbc

from entity.enrolment import Enrolment


class IEnrolmentDAO(ABC):
    """Contract for Enrolment data access operations."""

    @abstractmethod
    def create(
        self, enrolment: Enrolment, cursor: Optional[pyodbc.Cursor] = None
    ) -> Enrolment:
        """Insert a new Enrolment record and return it with generated enrolment_id."""

    @abstractmethod
    def get_by_id(
        self, enrolment_id: int, cursor: Optional[pyodbc.Cursor] = None
    ) -> Optional[Enrolment]:
        """Fetch an Enrolment by primary key ID."""

    @abstractmethod
    def get_by_employee_and_course(
        self,
        employee_id: int,
        course_id: int,
        cursor: Optional[pyodbc.Cursor] = None,
    ) -> Optional[Enrolment]:
        """Fetch an Enrolment by (employee_id, course_id), or None if absent."""

    @abstractmethod
    def get_by_employee(self, employee_id: int) -> List[Dict[str, Any]]:
        """Return an employee's enrolments joined with Course metadata."""

    @abstractmethod
    def get_by_course(self, course_id: int) -> List[Dict[str, Any]]:
        """Return all enrolments for a course joined with Employee metadata."""

    @abstractmethod
    def get_waitlisted_by_course(
        self, course_id: Optional[int] = None, cursor: Optional[pyodbc.Cursor] = None
    ) -> List[Dict[str, Any]]:
        """Return waitlisted enrolments in strict FIFO order (EnrolledAt, EnrolmentId)."""

    @abstractmethod
    def get_earliest_waitlisted(
        self, course_id: int, cursor: Optional[pyodbc.Cursor] = None
    ) -> Optional[Enrolment]:
        """Return the earliest waitlisted Enrolment for course_id in FIFO order."""

    @abstractmethod
    def count_active_enrolled(
        self,
        course_id: int,
        cursor: Optional[pyodbc.Cursor] = None,
        lock_for_update: bool = False,
    ) -> int:
        """Count active ENROLLED seats for course_id."""

    @abstractmethod
    def update_status(
        self,
        enrolment_id: int,
        new_status: str,
        completed_at: Optional[datetime] = None,
        cursor: Optional[pyodbc.Cursor] = None,
    ) -> Enrolment:
        """Update enrolment Status, CompletedAt, and UpdatedAt."""

    @abstractmethod
    def get_team_learning_progress(self, manager_id: int) -> List[Dict[str, Any]]:
        """Return course enrolment progress for employees reporting to manager_id."""
