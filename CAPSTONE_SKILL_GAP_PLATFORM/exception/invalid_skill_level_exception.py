"""Exception raised when an invalid skill proficiency level is supplied."""

from exception.validation_exception import ValidationException
from util.constants import MAX_SKILL_LEVEL, MIN_SKILL_LEVEL


class InvalidSkillLevelException(ValidationException):
    """Raised when a skill proficiency level is outside the valid 1–5 range (BR4)."""

    def __init__(self, level: object) -> None:
        super().__init__(
            f"Skill level '{level}' is invalid. Proficiency must be an integer "
            f"between {MIN_SKILL_LEVEL} and {MAX_SKILL_LEVEL}."
        )
        self.error_code = "INVALID_SKILL_LEVEL"
        self.level = level
