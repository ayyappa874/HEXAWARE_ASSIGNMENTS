"""EmployeeSkill domain entity representing an employee's current skill proficiency."""

from datetime import datetime
from typing import Optional

from util.validators import (
    validate_optional_positive_int,
    validate_positive_int,
    validate_skill_level,
)


class EmployeeSkill:
    """Represents a skill held by an employee and their current proficiency (1–5)."""

    def __init__(
        self,
        employee_id: int,
        skill_id: int,
        current_level: int,
        employee_skill_id: Optional[int] = None,
        last_updated: Optional[datetime] = None,
    ) -> None:
        self.employee_skill_id = employee_skill_id
        self.employee_id = employee_id
        self.skill_id = skill_id
        self.current_level = current_level
        self._last_updated = last_updated

    @property
    def employee_skill_id(self) -> Optional[int]:
        return self._employee_skill_id

    @employee_skill_id.setter
    def employee_skill_id(self, value: Optional[int]) -> None:
        self._employee_skill_id = validate_optional_positive_int(value, "EmployeeSkillId")

    @property
    def employee_id(self) -> int:
        return self._employee_id

    @employee_id.setter
    def employee_id(self, value: int) -> None:
        self._employee_id = validate_positive_int(value, "EmployeeId")

    @property
    def skill_id(self) -> int:
        return self._skill_id

    @skill_id.setter
    def skill_id(self, value: int) -> None:
        self._skill_id = validate_positive_int(value, "SkillId")

    @property
    def current_level(self) -> int:
        return self._current_level

    @current_level.setter
    def current_level(self, value: int) -> None:
        self._current_level = validate_skill_level(value)

    @property
    def last_updated(self) -> Optional[datetime]:
        return self._last_updated

    def __repr__(self) -> str:
        return (
            f"EmployeeSkill(employee_skill_id={self._employee_skill_id!r}, "
            f"employee_id={self._employee_id!r}, skill_id={self._skill_id!r}, "
            f"current_level={self._current_level!r})"
        )

    def __str__(self) -> str:
        return (
            f"Employee #{self._employee_id} -> Skill #{self._skill_id}: "
            f"Level {self._current_level}/5"
        )
