"""Exception hierarchy for validation, authorization, and business rules."""

from exception.base_exception import AgroMarketPlatformError


class ValidationException(AgroMarketPlatformError):
    """Raised when input data fails validation checks."""

    def __init__(self, message: str, error_code: str = "VALIDATION_ERROR") -> None:
        super().__init__(message, error_code=error_code)


class NotFoundException(AgroMarketPlatformError):
    """Raised when a requested entity or record does not exist."""

    def __init__(self, message: str, error_code: str = "NOT_FOUND") -> None:
        super().__init__(message, error_code=error_code)


class BusinessRuleException(AgroMarketPlatformError):
    """Raised when a domain business rule or DB integrity rule is violated."""

    def __init__(self, message: str, error_code: str = "BUSINESS_RULE_VIOLATION") -> None:
        super().__init__(message, error_code=error_code)


class AuthorizationException(BusinessRuleException):
    """Raised when authentication fails or a user lacks permission."""

    def __init__(self, message: str, error_code: str = "AUTHORIZATION_ERROR") -> None:
        super().__init__(message, error_code=error_code)


class InsufficientInventoryException(BusinessRuleException):
    """Raised when available or reserved batch inventory cannot satisfy a request."""

    def __init__(
        self,
        batch_id: int,
        requested: float,
        available: float,
    ) -> None:
        super().__init__(
            f"Insufficient inventory for batch {batch_id}: "
            f"requested {requested}, available {available}.",
            error_code="INSUFFICIENT_INVENTORY",
        )


class DuplicateRecordException(BusinessRuleException):
    """Raised when inserting a record violates uniqueness constraints (e.g., phone/email)."""

    def __init__(self, message: str) -> None:
        super().__init__(message, error_code="DUPLICATE_RECORD")


class InvalidQualityException(ValidationException):
    """Raised when initial quality score falls outside the valid range (0-10)."""

    def __init__(self, quality: object) -> None:
        super().__init__(
            f"Invalid quality score '{quality}'. Expected a number between 0 and 10.",
            error_code="INVALID_QUALITY_SCORE",
        )
