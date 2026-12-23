"""RoleSkillRequirement domain entity mapping roles to required skill levels."""

from typing import Optional

from util.validators import (
    validate_optional_positive_int,
    validate_positive_int,
    validate_skill_level,
)


class RoleSkillRequirement:
    """Represents a required proficiency level (1–5) for a skill in a given role."""

    def __init__(
        self,
        role_id: int,
        skill_id: int,
        required_level: int,
        requirement_id: Optional[int] = None,
    ) -> None:
        self.requirement_id = requirement_id
        self.role_id = role_id
        self.skill_id = skill_id
        self.required_level = required_level

    @property
    def requirement_id(self) -> Optional[int]:
        return self._requirement_id

    @requirement_id.setter
    def requirement_id(self, value: Optional[int]) -> None:
        self._requirement_id = validate_optional_positive_int(value, "RequirementId")

    @property
    def role_id(self) -> int:
        return self._role_id

    @role_id.setter
    def role_id(self, value: int) -> None:
        self._role_id = validate_positive_int(value, "RoleId")

    @property
    def skill_id(self) -> int:
        return self._skill_id

    @skill_id.setter
    def skill_id(self, value: int) -> None:
        self._skill_id = validate_positive_int(value, "SkillId")

    @property
    def required_level(self) -> int:
        return self._required_level

    @required_level.setter
    def required_level(self, value: int) -> None:
        self._required_level = validate_skill_level(value)

    def __repr__(self) -> str:
        return (
            f"RoleSkillRequirement(requirement_id={self._requirement_id!r}, "
            f"role_id={self._role_id!r}, skill_id={self._skill_id!r}, "
            f"required_level={self._required_level!r})"
        )

    def __str__(self) -> str:
        return (
            f"Role #{self._role_id} requires Skill #{self._skill_id} "
            f"at level {self._required_level}"
        )
