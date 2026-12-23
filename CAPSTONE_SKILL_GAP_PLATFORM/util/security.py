"""Security helpers for educational password hashing and RBAC permission checks."""

import hashlib
import hmac
import os
from typing import Iterable

from entity.employee import Employee
from exception.business_rule_exception import AuthorizationException
from exception.validation_exception import ValidationException

_HASH_ALGORITHM = "pbkdf2_sha256"
_DEFAULT_ITERATIONS = 100_000


def hash_password(plain_password: str, iterations: int = _DEFAULT_ITERATIONS) -> str:
    """Hash a plaintext password using salted PBKDF2-HMAC-SHA256.

    Note: Suitable for an educational console capstone so plaintext passwords
    are never persisted; production systems should use Argon2/bcrypt with full IAM.
    """
    if not isinstance(plain_password, str) or len(plain_password) < 6:
        raise ValidationException("Password must be at least 6 characters long.")
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", plain_password.encode("utf-8"), salt, iterations
    )
    return f"{_HASH_ALGORITHM}${iterations}${salt.hex()}${digest.hex()}"


def verify_password(plain_password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored PBKDF2-HMAC-SHA256 hash."""
    if not isinstance(plain_password, str) or not isinstance(stored_hash, str):
        return False
    parts = stored_hash.split("$")
    if len(parts) != 4 or parts[0] != _HASH_ALGORITHM:
        return False
    try:
        iterations = int(parts[1])
        salt = bytes.fromhex(parts[2])
        expected_digest = bytes.fromhex(parts[3])
    except ValueError:
        return False

    actual_digest = hashlib.pbkdf2_hmac(
        "sha256", plain_password.encode("utf-8"), salt, iterations
    )
    return hmac.compare_digest(actual_digest, expected_digest)


def require_role(actor: Employee, allowed_roles: Iterable[str]) -> None:
    """Enforce service-layer role-based access control (RBAC)."""
    if actor is None:
        raise AuthorizationException("Authentication is required to perform this action.")
    allowed_set = set(allowed_roles)
    if actor.user_role not in allowed_set:
        allowed_text = ", ".join(sorted(allowed_set))
        raise AuthorizationException(
            f"Access denied for role '{actor.user_role}'. Required role(s): {allowed_text}."
        )
