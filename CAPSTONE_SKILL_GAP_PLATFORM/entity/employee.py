"""Employee domain entity representing a platform user and learner."""

from datetime import datetime
from typing import Optional

from exception.validation_exception import ValidationException
from util.constants import ROLE_EMPLOYEE
from util.validators import (
    validate_email,
    validate_non_empty_string,
    validate_optional_positive_int,
    validate_positive_int,
    validate_user_role,
)


class Employee:
    """Represents an employee, manager, or L&D administrator in the organization."""

    def __init__(
        self,
        employee_code: str,
        full_name: str,
        email: str,
        password_hash: str,
        role_id: int,
        user_role: str = ROLE_EMPLOYEE,
        manager_id: Optional[int] = None,
        is_active: bool = True,
        employee_id: Optional[int] = None,
        created_at: Optional[datetime] = None,
    ) -> None:
        self._employee_id: Optional[int] = None
        self.employee_id = employee_id
        self.employee_code = employee_code
        self.full_name = full_name
        self.email = email
        self.password_hash = password_hash
        self.user_role = user_role
        self.role_id = role_id
        self.manager_id = manager_id
        self.is_active = is_active
        self._created_at = created_at

    @property
    def employee_id(self) -> Optional[int]:
        return self._employee_id

    @employee_id.setter
    def employee_id(self, value: Optional[int]) -> None:
        self._employee_id = validate_optional_positive_int(value, "EmployeeId")

    @property
    def employee_code(self) -> str:
        return self._employee_code

    @employee_code.setter
    def employee_code(self, value: str) -> None:
        self._employee_code = validate_non_empty_string(
            value, "EmployeeCode", max_length=20
        ).upper()

    @property
    def full_name(self) -> str:
        return self._full_name

    @full_name.setter
    def full_name(self, value: str) -> None:
        self._full_name = validate_non_empty_string(value, "FullName", max_length=120)

    @property
    def email(self) -> str:
        return self._email

    @email.setter
    def email(self, value: str) -> None:
        self._email = validate_email(value)

    @property
    def password_hash(self) -> str:
        return self._password_hash

    @password_hash.setter
    def password_hash(self, value: str) -> None:
        self._password_hash = validate_non_empty_string(
            value, "PasswordHash", max_length=256
        )

    @property
    def user_role(self) -> str:
        return self._user_role

    @user_role.setter
    def user_role(self, value: str) -> None:
        self._user_role = validate_user_role(value)

    @property
    def role_id(self) -> int:
        return self._role_id

    @role_id.setter
    def role_id(self, value: int) -> None:
        self._role_id = validate_positive_int(value, "RoleId")

    @property
    def manager_id(self) -> Optional[int]:
        return self._manager_id

    @manager_id.setter
    def manager_id(self, value: Optional[int]) -> None:
        validated = validate_optional_positive_int(value, "ManagerId")
        if validated is not None and self._employee_id is not None and validated == self._employee_id:
            raise ValidationException("An employee cannot be assigned as their own manager.")
        self._manager_id = validated

    @property
    def is_active(self) -> bool:
        return self._is_active

    @is_active.setter
    def is_active(self, value: bool) -> None:
        if not isinstance(value, bool):
            raise ValidationException("IsActive must be a boolean.")
        self._is_active = value

    @property
    def created_at(self) -> Optional[datetime]:
        return self._created_at

    def __repr__(self) -> str:
        # Never expose password_hash in string representations or logs
        return (
            f"Employee(employee_id={self._employee_id!r}, "
            f"employee_code={self._employee_code!r}, "
            f"full_name={self._full_name!r}, user_role={self._user_role!r})"
        )

    def __str__(self) -> str:
        return f"{self._employee_code} - {self._full_name} ({self._user_role})"
