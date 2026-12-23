"""Course domain entity representing an upskilling training course."""

from datetime import datetime
from typing import Optional

from exception.validation_exception import ValidationException
from util.validators import (
    validate_non_empty_string,
    validate_optional_positive_int,
    validate_optional_string,
    validate_positive_int,
)


class Course:
    """Represents a training course with seat capacity and active status."""

    def __init__(
        self,
        course_code: str,
        title: str,
        capacity: int,
        description: Optional[str] = None,
        is_active: bool = True,
        course_id: Optional[int] = None,
        created_at: Optional[datetime] = None,
    ) -> None:
        self.course_id = course_id
        self.course_code = course_code
        self.title = title
        self.description = description
        self.capacity = capacity
        self.is_active = is_active
        self._created_at = created_at

    @property
    def course_id(self) -> Optional[int]:
        return self._course_id

    @course_id.setter
    def course_id(self, value: Optional[int]) -> None:
        self._course_id = validate_optional_positive_int(value, "CourseId")

    @property
    def course_code(self) -> str:
        return self._course_code

    @course_code.setter
    def course_code(self, value: str) -> None:
        self._course_code = validate_non_empty_string(
            value, "CourseCode", max_length=30
        ).upper()

    @property
    def title(self) -> str:
        return self._title

    @title.setter
    def title(self, value: str) -> None:
        self._title = validate_non_empty_string(value, "Title", max_length=150)

    @property
    def description(self) -> Optional[str]:
        return self._description

    @description.setter
    def description(self, value: Optional[str]) -> None:
        self._description = validate_optional_string(value, "Description", max_length=500)

    @property
    def capacity(self) -> int:
        return self._capacity

    @capacity.setter
    def capacity(self, value: int) -> None:
        self._capacity = validate_positive_int(value, "Capacity")

    @property
    def is_active(self) -> bool:
        return self._is_active

    @is_active.setter
    def is_active(self, value: bool) -> None:
        if not isinstance(value, bool):
            raise ValidationException("IsActive must be a boolean.")
        self._is_active = value

    @property
    def created_at(self) -> Optional[datetime]:
        return self._created_at

    def __repr__(self) -> str:
        return (
            f"Course(course_id={self._course_id!r}, course_code={self._course_code!r}, "
            f"title={self._title!r}, capacity={self._capacity!r})"
        )

    def __str__(self) -> str:
        return f"{self._course_code} - {self._title} (Capacity: {self._capacity})"
