"""Buyer domain entity."""

from datetime import datetime
from typing import Any, Dict, Optional

from util.validators import (
    validate_email,
    validate_non_empty_string,
    validate_optional_string,
    validate_phone,
)


class Buyer:
    """Represents a registered marketplace buyer in AgroMarketDB."""

    def __init__(
        self,
        buyer_name: str,
        phone: str,
        email: Optional[str] = None,
        address: Optional[str] = None,
        buyer_id: Optional[int] = None,
        created_at: Optional[datetime] = None,
    ) -> None:
        self._buyer_id = buyer_id
        self.buyer_name = buyer_name
        self.phone = phone
        self.email = email
        self.address = address
        self._created_at = created_at

    @property
    def buyer_id(self) -> Optional[int]:
        return self._buyer_id

    @property
    def buyer_name(self) -> str:
        return self._buyer_name

    @buyer_name.setter
    def buyer_name(self, value: str) -> None:
        self._buyer_name = validate_non_empty_string(value, "Buyer name", min_length=2, max_length=100)

    @property
    def phone(self) -> str:
        return self._phone

    @phone.setter
    def phone(self, value: str) -> None:
        self._phone = validate_phone(value)

    @property
    def email(self) -> Optional[str]:
        return self._email

    @email.setter
    def email(self, value: Optional[str]) -> None:
        self._email = validate_email(value, required=False)

    @property
    def address(self) -> Optional[str]:
        return self._address

    @address.setter
    def address(self, value: Optional[str]) -> None:
        self._address = validate_optional_string(value, "Address", max_length=300)

    @property
    def created_at(self) -> Optional[datetime]:
        return self._created_at

    def to_dict(self) -> Dict[str, Any]:
        return {
            "buyer_id": self._buyer_id,
            "buyer_name": self._buyer_name,
            "phone": self._phone,
            "email": self._email,
            "address": self._address,
            "created_at": self._created_at.isoformat() if self._created_at else None,
        }
