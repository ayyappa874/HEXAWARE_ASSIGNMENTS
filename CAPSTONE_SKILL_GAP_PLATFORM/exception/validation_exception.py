"""Exception raised when input data fails format or domain validation."""

from exception.base_exception import SkillGapPlatformError


class ValidationException(SkillGapPlatformError):
    """Raised when required fields, types, or constraints fail validation."""

    def __init__(self, message: str) -> None:
        super().__init__(message=message, error_code="VALIDATION_ERROR")
