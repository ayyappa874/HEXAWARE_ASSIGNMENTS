"""Enrolment domain entity representing an employee's course enrolment lifecycle."""

from datetime import datetime
from typing import Optional

from util.constants import ALLOWED_ENROLMENT_TRANSITIONS, STATUS_ENROLLED
from util.validators import (
    validate_enrolment_status,
    validate_optional_positive_int,
    validate_positive_int,
)


class Enrolment:
    """Represents an employee's enrolment, waitlist, completion, or drop record."""

    def __init__(
        self,
        employee_id: int,
        course_id: int,
        status: str = STATUS_ENROLLED,
        enrolment_id: Optional[int] = None,
        enrolled_at: Optional[datetime] = None,
        completed_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
    ) -> None:
        self.enrolment_id = enrolment_id
        self.employee_id = employee_id
        self.course_id = course_id
        self.status = status
        self._enrolled_at = enrolled_at
        self._completed_at = completed_at
        self._updated_at = updated_at

    @property
    def enrolment_id(self) -> Optional[int]:
        return self._enrolment_id

    @enrolment_id.setter
    def enrolment_id(self, value: Optional[int]) -> None:
        self._enrolment_id = validate_optional_positive_int(value, "EnrolmentId")

    @property
    def employee_id(self) -> int:
        return self._employee_id

    @employee_id.setter
    def employee_id(self, value: int) -> None:
        self._employee_id = validate_positive_int(value, "EmployeeId")

    @property
    def course_id(self) -> int:
        return self._course_id

    @course_id.setter
    def course_id(self, value: int) -> None:
        self._course_id = validate_positive_int(value, "CourseId")

    @property
    def status(self) -> str:
        return self._status

    @status.setter
    def status(self, value: str) -> None:
        self._status = validate_enrolment_status(value)

    @property
    def enrolled_at(self) -> Optional[datetime]:
        return self._enrolled_at

    @property
    def completed_at(self) -> Optional[datetime]:
        return self._completed_at

    @property
    def updated_at(self) -> Optional[datetime]:
        return self._updated_at

    def can_transition_to(self, next_status: str) -> bool:
        """Check whether transitioning from current status to next_status is valid."""
        normalized = validate_enrolment_status(next_status)
        allowed = ALLOWED_ENROLMENT_TRANSITIONS.get(self._status, frozenset())
        return normalized in allowed

    def __repr__(self) -> str:
        return (
            f"Enrolment(enrolment_id={self._enrolment_id!r}, "
            f"employee_id={self._employee_id!r}, course_id={self._course_id!r}, "
            f"status={self._status!r})"
        )

    def __str__(self) -> str:
        return (
            f"Enrolment #{self._enrolment_id or 'NEW'}: Employee #{self._employee_id} -> "
            f"Course #{self._course_id} [{self._status}]"
        )
