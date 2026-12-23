"""Exception raised when a requested database record cannot be found."""

from typing import Optional

from exception.base_exception import SkillGapPlatformError


class NotFoundException(SkillGapPlatformError):
    """Raised when an entity lookup by ID or unique key returns no match."""

    def __init__(self, message: str, entity_name: Optional[str] = None) -> None:
        super().__init__(message=message, error_code="NOT_FOUND")
        self.entity_name = entity_name
