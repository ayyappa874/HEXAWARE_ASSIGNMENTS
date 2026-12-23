"""Password hashing (PBKDF2-HMAC-SHA256) and RBAC helpers."""

import hashlib
import hmac
import secrets
from typing import Iterable

from exception.domain_exceptions import AuthorizationException, ValidationException

_PBKDF2_ITERATIONS = 120_000
_SALT_BYTES = 16


def hash_password(plain_password: str) -> str:
    """Hash a plain-text password using salted PBKDF2-HMAC-SHA256."""
    if not isinstance(plain_password, str) or len(plain_password) < 6:
        raise ValidationException("Password must be at least 6 characters long.")
    salt = secrets.token_hex(_SALT_BYTES)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        plain_password.encode("utf-8"),
        salt.encode("utf-8"),
        _PBKDF2_ITERATIONS,
    ).hex()
    return f"pbkdf2_sha256${_PBKDF2_ITERATIONS}${salt}${digest}"


def verify_password(plain_password: str, stored_hash: str) -> bool:
    """Verify a plain-text password against a stored PBKDF2 hash in constant time."""
    if not plain_password or not stored_hash:
        return False
    parts = stored_hash.split("$")
    if len(parts) != 4 or parts[0] != "pbkdf2_sha256":
        return False
    try:
        iterations = int(parts[1])
    except ValueError:
        return False
    salt, expected_digest = parts[2], parts[3]
    computed = hashlib.pbkdf2_hmac(
        "sha256",
        plain_password.encode("utf-8"),
        salt.encode("utf-8"),
        iterations,
    ).hex()
    return hmac.compare_digest(computed, expected_digest)


def require_role(actor_role: str, allowed_roles: Iterable[str], action: str = "this action") -> None:
    """Enforce role-based access control at the service layer."""
    allowed = {r.upper() for r in allowed_roles}
    if not actor_role or actor_role.upper() not in allowed:
        raise AuthorizationException(
            f"Role '{actor_role}' is not authorized to perform {action}. "
            f"Required: {', '.join(sorted(allowed))}."
        )
