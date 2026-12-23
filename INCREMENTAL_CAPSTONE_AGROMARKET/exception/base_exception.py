"""Base exception class for the AgroMarket Intelligence Platform."""


class AgroMarketPlatformError(Exception):
    """Base error carrying a human-readable message and machine-readable code."""

    def __init__(self, message: str, error_code: str = "PLATFORM_ERROR") -> None:
        super().__init__(message)
        self.message = message
        self.error_code = error_code

    def __str__(self) -> str:
        return f"[{self.error_code}] {self.message}"
