"""AppUser domain entity for RBAC portal authentication."""

from datetime import datetime
from typing import Any, Dict, Optional

from util.constants import ACCOUNT_ACTIVE, VALID_ACCOUNT_STATUSES
from util.validators import validate_email, validate_non_empty_string, validate_user_role
from exception.domain_exceptions import ValidationException


class AppUser:
    """Represents an authenticated portal account (FARMER, BUYER, or MARKET_ADMIN)."""

    def __init__(
        self,
        user_code: str,
        full_name: str,
        email: str,
        password_hash: str,
        user_role: str,
        account_status: str = ACCOUNT_ACTIVE,
        linked_farmer_id: Optional[int] = None,
        linked_buyer_id: Optional[int] = None,
        user_id: Optional[int] = None,
        created_at: Optional[datetime] = None,
    ) -> None:
        self._user_id = user_id
        self.user_code = user_code
        self.full_name = full_name
        self.email = email
        self._password_hash = password_hash
        self.user_role = user_role
        self.account_status = account_status
        self._linked_farmer_id = linked_farmer_id
        self._linked_buyer_id = linked_buyer_id
        self._created_at = created_at

    @property
    def user_id(self) -> Optional[int]:
        return self._user_id

    @property
    def user_code(self) -> str:
        return self._user_code

    @user_code.setter
    def user_code(self, value: str) -> None:
        self._user_code = validate_non_empty_string(value, "User code", min_length=3, max_length=30).upper()

    @property
    def full_name(self) -> str:
        return self._full_name

    @full_name.setter
    def full_name(self, value: str) -> None:
        self._full_name = validate_non_empty_string(value, "Full name", min_length=2, max_length=100)

    @property
    def email(self) -> str:
        return self._email

    @email.setter
    def email(self, value: str) -> None:
        cleaned = validate_email(value, required=True)
        assert cleaned is not None
        self._email = cleaned

    @property
    def password_hash(self) -> str:
        return self._password_hash

    @property
    def user_role(self) -> str:
        return self._user_role

    @user_role.setter
    def user_role(self, value: str) -> None:
        self._user_role = validate_user_role(value)

    @property
    def account_status(self) -> str:
        return self._account_status

    @account_status.setter
    def account_status(self, value: str) -> None:
        cleaned = validate_non_empty_string(value, "Account status", max_length=20).upper()
        if cleaned not in VALID_ACCOUNT_STATUSES:
            raise ValidationException(
                f"Invalid account status '{value}'. Allowed: {', '.join(sorted(VALID_ACCOUNT_STATUSES))}."
            )
        self._account_status = cleaned

    @property
    def linked_farmer_id(self) -> Optional[int]:
        return self._linked_farmer_id

    @property
    def linked_buyer_id(self) -> Optional[int]:
        return self._linked_buyer_id

    @property
    def created_at(self) -> Optional[datetime]:
        return self._created_at

    def to_safe_dict(self) -> Dict[str, Any]:
        """Serialize user without exposing password_hash."""
        return {
            "user_id": self._user_id,
            "user_code": self._user_code,
            "full_name": self._full_name,
            "email": self._email,
            "user_role": self._user_role,
            "account_status": self._account_status,
            "linked_farmer_id": self._linked_farmer_id,
            "linked_buyer_id": self._linked_buyer_id,
            "created_at": self._created_at.isoformat() if self._created_at else None,
        }
