"""Shared input validation helpers used across entity and service layers."""

import re
from typing import Optional

from exception.domain_exceptions import InvalidQualityException, ValidationException
from util.constants import (
    MAX_QUALITY_SCORE,
    MIN_QUALITY_SCORE,
    VALID_DELIVERY_STATUSES,
    VALID_ORDER_STATUSES,
    VALID_USER_ROLES,
)

_EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
_PHONE_PATTERN = re.compile(r"^[0-9+\-\s]{10,15}$")


def validate_non_empty_string(
    value: object, field_name: str, min_length: int = 1, max_length: Optional[int] = None
) -> str:
    """Validate that a value is a non-blank string within length limits."""
    if not isinstance(value, str) or not value.strip():
        raise ValidationException(f"{field_name} must be a non-empty string.")
    cleaned = value.strip()
    if len(cleaned) < min_length:
        raise ValidationException(
            f"{field_name} must be at least {min_length} characters long."
        )
    if max_length is not None and len(cleaned) > max_length:
        raise ValidationException(
            f"{field_name} cannot exceed {max_length} characters (got {len(cleaned)})."
        )
    return cleaned


def validate_optional_string(
    value: Optional[str], field_name: str, max_length: int
) -> Optional[str]:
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


def validate_positive_float(value: object, field_name: str) -> float:
    """Validate that a value is a finite positive number (> 0)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationException(f"{field_name} must be a numeric value.")
    num = float(value)
    if num <= 0:
        raise ValidationException(f"{field_name} must be greater than 0.")
    return num


def validate_non_negative_float(value: object, field_name: str) -> float:
    """Validate that a value is a finite non-negative number (>= 0)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationException(f"{field_name} must be a numeric value.")
    num = float(value)
    if num < 0:
        raise ValidationException(f"{field_name} cannot be negative.")
    return num


def validate_phone(phone: object) -> str:
    """Validate a 10-15 character phone number."""
    cleaned = validate_non_empty_string(phone, "Phone", min_length=10, max_length=15)
    if not _PHONE_PATTERN.match(cleaned):
        raise ValidationException(f"Phone '{phone}' contains invalid characters.")
    return cleaned


def validate_email(email: Optional[str], required: bool = False) -> Optional[str]:
    """Validate and normalize an email address."""
    if email is None or (isinstance(email, str) and not email.strip()):
        if required:
            raise ValidationException("Email is required.")
        return None
    cleaned = validate_non_empty_string(email, "Email", max_length=255).lower()
    if not _EMAIL_PATTERN.match(cleaned):
        raise ValidationException(f"Email '{email}' is not a valid email address.")
    return cleaned


def validate_quality_score(score: object) -> float:
    """Validate initial quality score in range [0, 10]."""
    if isinstance(score, bool) or not isinstance(score, (int, float)):
        raise InvalidQualityException(score)
    val = float(score)
    if val < MIN_QUALITY_SCORE or val > MAX_QUALITY_SCORE:
        raise InvalidQualityException(score)
    return val


def validate_humidity(humidity: object) -> float:
    """Validate storage humidity percentage in range [0, 100]."""
    if isinstance(humidity, bool) or not isinstance(humidity, (int, float)):
        raise ValidationException("Humidity must be a number between 0 and 100.")
    val = float(humidity)
    if val < 0 or val > 100:
        raise ValidationException("Humidity must be between 0 and 100.")
    return val


def validate_user_role(user_role: object) -> str:
    """Validate that user_role is one of FARMER, BUYER, or MARKET_ADMIN."""
    cleaned = validate_non_empty_string(user_role, "UserRole", max_length=20).upper()
    if cleaned not in VALID_USER_ROLES:
        allowed = ", ".join(sorted(VALID_USER_ROLES))
        raise ValidationException(f"Invalid user role '{user_role}'. Allowed: {allowed}.")
    return cleaned


def validate_order_status(status: object) -> str:
    """Validate that an order status is recognized."""
    cleaned = validate_non_empty_string(status, "OrderStatus", max_length=30)
    matched = next((s for s in VALID_ORDER_STATUSES if s.lower() == cleaned.lower()), None)
    if matched is None:
        allowed = ", ".join(sorted(VALID_ORDER_STATUSES))
        raise ValidationException(f"Invalid order status '{status}'. Allowed: {allowed}.")
    return matched


def validate_delivery_status(status: object) -> str:
    """Validate that a delivery status is recognized."""
    cleaned = validate_non_empty_string(status, "DeliveryStatus", max_length=30)
    matched = next((s for s in VALID_DELIVERY_STATUSES if s.lower() == cleaned.lower()), None)
    if matched is None:
        allowed = ", ".join(sorted(VALID_DELIVERY_STATUSES))
        raise ValidationException(f"Invalid delivery status '{status}'. Allowed: {allowed}.")
    return matched
