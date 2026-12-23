"""Shared input validation helpers used across entity and service layers."""

import re
from typing import Optional

from exception.invalid_skill_level_exception import InvalidSkillLevelException
from exception.validation_exception import ValidationException
from util.constants import (
    MAX_SKILL_LEVEL,
    MIN_SKILL_LEVEL,
    VALID_ENROLMENT_STATUSES,
    VALID_USER_ROLES,
)

_EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def validate_non_empty_string(value: object, field_name: str, max_length: Optional[int] = None) -> str:
    """Validate that a value is a non-blank string within an optional length limit."""
    if not isinstance(value, str) or not value.strip():
        raise ValidationException(f"{field_name} must be a non-empty string.")
    cleaned = value.strip()
    if max_length is not None and len(cleaned) > max_length:
        raise ValidationException(
            f"{field_name} cannot exceed {max_length} characters (got {len(cleaned)})."
        )
    return cleaned


def validate_optional_string(value: Optional[str], field_name: str, max_length: int) -> Optional[str]:
    """Validate an optional string field, normalizing blank strings to None."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValidationException(f"{field_name} must be a string or None.")
    cleaned = value.strip()
    if not cleaned:
        return None
    if len(cleaned) > max_length:
        raise ValidationException(
            f"{field_name} cannot exceed {max_length} characters (got {len(cleaned)})."
        )
    return cleaned


def validate_positive_int(value: object, field_name: str) -> int:
    """Validate that a value is a positive integer (> 0), rejecting booleans."""
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValidationException(f"{field_name} must be a positive integer.")
    return value


def validate_optional_positive_int(value: Optional[int], field_name: str) -> Optional[int]:
    """Validate an optional positive integer ID."""
    if value is None:
        return None
    return validate_positive_int(value, field_name)


def validate_email(email: object) -> str:
    """Validate and normalize an email address."""
    cleaned = validate_non_empty_string(email, "Email", max_length=150).lower()
    if not _EMAIL_PATTERN.match(cleaned):
        raise ValidationException(f"Email '{email}' is not a valid email address.")
    return cleaned


def validate_skill_level(level: object) -> int:
    """Validate BR4: skill proficiency must be an integer between 1 and 5."""
    if isinstance(level, bool) or not isinstance(level, int):
        raise InvalidSkillLevelException(level)
    if level < MIN_SKILL_LEVEL or level > MAX_SKILL_LEVEL:
        raise InvalidSkillLevelException(level)
    return level


def validate_user_role(user_role: object) -> str:
    """Validate that user_role is one of EMPLOYEE, MANAGER, or LD_ADMIN."""
    cleaned = validate_non_empty_string(user_role, "UserRole", max_length=20).upper()
    if cleaned not in VALID_USER_ROLES:
        allowed = ", ".join(sorted(VALID_USER_ROLES))
        raise ValidationException(f"Invalid user role '{user_role}'. Allowed: {allowed}.")
    return cleaned


def validate_enrolment_status(status: object) -> str:
    """Validate that status is a recognized enrolment lifecycle state."""
    cleaned = validate_non_empty_string(status, "Status", max_length=20).upper()
    if cleaned not in VALID_ENROLMENT_STATUSES:
        allowed = ", ".join(sorted(VALID_ENROLMENT_STATUSES))
        raise ValidationException(f"Invalid enrolment status '{status}'. Allowed: {allowed}.")
    return cleaned
