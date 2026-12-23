"""Exception raised when a business rule or state-transition invariant fails."""

from exception.base_exception import SkillGapPlatformError


class BusinessRuleException(SkillGapPlatformError):
    """Raised when an operation violates a domain rule or authorization policy."""

    def __init__(self, message: str, error_code: str = "BUSINESS_RULE_VIOLATION") -> None:
        super().__init__(message=message, error_code=error_code)


class AuthorizationException(BusinessRuleException):
    """Raised when a user lacks permission to perform the requested operation."""

    def __init__(self, message: str) -> None:
        super().__init__(message=message, error_code="UNAUTHORIZED_OPERATION")
