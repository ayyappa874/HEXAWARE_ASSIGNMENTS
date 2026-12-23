"""Role domain entity representing an organizational job role."""

from datetime import datetime
from typing import Optional

from util.validators import (
    validate_non_empty_string,
    validate_optional_positive_int,
    validate_optional_string,
)


class Role:
    """Represents an organizational role with required competencies."""

    def __init__(
        self,
        role_name: str,
        description: Optional[str] = None,
        role_id: Optional[int] = None,
        created_at: Optional[datetime] = None,
    ) -> None:
        self.role_id = role_id
        self.role_name = role_name
        self.description = description
        self._created_at = created_at

    @property
    def role_id(self) -> Optional[int]:
        return self._role_id

    @role_id.setter
    def role_id(self, value: Optional[int]) -> None:
        self._role_id = validate_optional_positive_int(value, "RoleId")

    @property
    def role_name(self) -> str:
        return self._role_name

    @role_name.setter
    def role_name(self, value: str) -> None:
        self._role_name = validate_non_empty_string(value, "RoleName", max_length=100)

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
        return f"Role(role_id={self._role_id!r}, role_name={self._role_name!r})"

    def __str__(self) -> str:
        return f"Role #{self._role_id or 'NEW'}: {self._role_name}"
