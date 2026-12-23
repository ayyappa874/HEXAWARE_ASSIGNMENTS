"""Base exception class for the Skill-Gap and Upskilling Learning Platform."""

from typing import Optional


class SkillGapPlatformError(Exception):
    """Base domain exception from which all application exceptions inherit."""

    def __init__(self, message: str, error_code: Optional[str] = None) -> None:
        super().__init__(message)
        self.message = message
        self.error_code = error_code or self.__class__.__name__

    def __str__(self) -> str:
        return f"[{self.error_code}] {self.message}"
