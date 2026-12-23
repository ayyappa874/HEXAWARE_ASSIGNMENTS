"""Skill domain entity representing a technical or professional competency."""

from datetime import datetime
from typing import Optional

from util.validators import (
    validate_non_empty_string,
    validate_optional_positive_int,
    validate_optional_string,
)


class Skill:
    """Represents a measurable skill tracked across roles, employees, and courses."""

    def __init__(
        self,
        skill_name: str,
        category: str,
        description: Optional[str] = None,
        skill_id: Optional[int] = None,
        created_at: Optional[datetime] = None,
    ) -> None:
        self.skill_id = skill_id
        self.skill_name = skill_name
        self.category = category
        self.description = description
        self._created_at = created_at

    @property
    def skill_id(self) -> Optional[int]:
        return self._skill_id

    @skill_id.setter
    def skill_id(self, value: Optional[int]) -> None:
        self._skill_id = validate_optional_positive_int(value, "SkillId")

    @property
    def skill_name(self) -> str:
        return self._skill_name

    @skill_name.setter
    def skill_name(self, value: str) -> None:
        self._skill_name = validate_non_empty_string(value, "SkillName", max_length=100)

    @property
    def category(self) -> str:
        return self._category

    @category.setter
    def category(self, value: str) -> None:
        self._category = validate_non_empty_string(value, "Category", max_length=80)

    @property
    def description(self) -> Optional[str]:
        return self._description

    @description.setter
    def description(self, value: Optional[str]) -> None:
        self._description = validate_optional_string(value, "Description", max_length=500)

    @property
    def created_at(self) -> Optional[datetime]:
        return self._created_at

    def __repr__(self) -> str:
        return (
            f"Skill(skill_id={self._skill_id!r}, "
            f"skill_name={self._skill_name!r}, category={self._category!r})"
        )

    def __str__(self) -> str:
        return f"Skill #{self._skill_id or 'NEW'}: {self._skill_name} [{self._category}]"
