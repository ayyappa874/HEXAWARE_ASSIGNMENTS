"""Authentication & user approval service with RBAC enforcement."""

from typing import List, Optional

from dao.interfaces.dao_interfaces import IBuyerDAO, IFarmerDAO, IUserDAO
from entity.app_user import AppUser
from entity.buyer import Buyer
from entity.farmer import Farmer
from exception.domain_exceptions import (
    AuthorizationException,
    BusinessRuleException,
    NotFoundException,
    ValidationException,
)
from logging_service.activity_log_service import ActivityLogService
from util.constants import (
    ACCOUNT_ACTIVE,
    ACCOUNT_PENDING,
    ACCOUNT_REJECTED,
    OP_USER_APPROVED,
    OP_USER_REGISTERED,
    OP_USER_REJECTED,
    ROLE_BUYER,
    ROLE_FARMER,
    ROLE_MARKET_ADMIN,
)
from util.security import hash_password, require_role, verify_password


class AuthService:
    """Handles login, pending self-registration, and admin account approval."""

    def __init__(
        self,
        user_dao: IUserDAO,
        farmer_dao: IFarmerDAO,
        buyer_dao: IBuyerDAO,
        activity_log_service: ActivityLogService,
        db_manager: Optional[object] = None,
    ) -> None:
        self._user_dao = user_dao
        self._farmer_dao = farmer_dao
        self._buyer_dao = buyer_dao
        self._audit = activity_log_service
        self._db_manager = db_manager

    def authenticate(self, identifier: str, plain_password: str) -> AppUser:
        if not identifier or not plain_password:
            raise AuthorizationException("User code/email and password are required.")
        user = self._user_dao.get_by_identifier(identifier)
        if user is None or not verify_password(plain_password, user.password_hash):
            raise AuthorizationException("Invalid credentials. Please verify your ID/email and password.")
        if user.account_status == ACCOUNT_PENDING:
            raise AuthorizationException("Your account is still PENDING approval by a Market Admin.")
        if user.account_status == ACCOUNT_REJECTED:
            raise AuthorizationException("Your account request was REJECTED by a Market Admin.")
        return user

    def request_registration(
        self,
        user_code: str,
        full_name: str,
        email: str,
        plain_password: str,
        requested_role: str,
    ) -> AppUser:
        role = requested_role.strip().upper()
        if role not in {ROLE_FARMER, ROLE_BUYER}:
            raise ValidationException("Self-registration is allowed only for FARMER or BUYER roles.")
        if self._user_dao.get_by_identifier(email) or self._user_dao.get_by_identifier(user_code):
            raise BusinessRuleException("A user with that email or user code already exists.")

        user = AppUser(
            user_code=user_code,
            full_name=full_name,
            email=email,
            password_hash=hash_password(plain_password),
            user_role=role,
            account_status=ACCOUNT_PENDING,
        )
        created = self._user_dao.create(user)
        self._audit.record(
            OP_USER_REGISTERED,
            created.user_code,
            created.user_code,
            {"role": created.user_role, "status": created.account_status},
        )
        return created

    def get_user_by_id(self, user_id: int) -> Optional[AppUser]:
        """Return a user account by ID (used for session lookup)."""
        return self._user_dao.get_by_id(user_id)

    def list_pending_users(self, actor: AppUser) -> List[AppUser]:
        require_role(actor.user_role, {ROLE_MARKET_ADMIN}, "list pending accounts")
        return self._user_dao.get_pending()

    def list_all_users(self, actor: AppUser) -> List[AppUser]:
        require_role(actor.user_role, {ROLE_MARKET_ADMIN}, "list all accounts")
        return self._user_dao.get_all()

    def approve_user(
        self,
        actor: AppUser,
        user_id: int,
        phone: Optional[str] = None,
        address: Optional[str] = None,
    ) -> AppUser:
        require_role(actor.user_role, {ROLE_MARKET_ADMIN}, "approve user accounts")
        user = self._user_dao.get_by_id(user_id)
        if user is None:
            raise NotFoundException(f"User ID {user_id} not found.")
        if user.account_status != ACCOUNT_PENDING:
            raise BusinessRuleException(f"User {user.user_code} is not pending (status={user.account_status}).")

        linked_farmer_id = user.linked_farmer_id
        linked_buyer_id = user.linked_buyer_id

        if user.user_role == ROLE_FARMER and linked_farmer_id is None and phone:
            farmer = self._farmer_dao.create(
                Farmer(farmer_name=user.full_name, phone=phone, email=user.email, address=address)
            )
            linked_farmer_id = farmer.farmer_id
        elif user.user_role == ROLE_BUYER and linked_buyer_id is None and phone:
            buyer = self._buyer_dao.create(
                Buyer(buyer_name=user.full_name, phone=phone, email=user.email, address=address)
            )
            linked_buyer_id = buyer.buyer_id

        updated = self._user_dao.update_status(
            user_id=user_id,
            account_status=ACCOUNT_ACTIVE,
            linked_farmer_id=linked_farmer_id,
            linked_buyer_id=linked_buyer_id,
        )
        assert updated is not None
        self._audit.record(
            OP_USER_APPROVED,
            updated.user_code,
            actor.user_code,
            {
                "role": updated.user_role,
                "linked_farmer_id": updated.linked_farmer_id,
                "linked_buyer_id": updated.linked_buyer_id,
            },
        )
        return updated

    def reject_user(self, actor: AppUser, user_id: int) -> AppUser:
        require_role(actor.user_role, {ROLE_MARKET_ADMIN}, "reject user accounts")
        user = self._user_dao.get_by_id(user_id)
        if user is None:
            raise NotFoundException(f"User ID {user_id} not found.")
        updated = self._user_dao.update_status(user_id=user_id, account_status=ACCOUNT_REJECTED)
        assert updated is not None
        self._audit.record(
            OP_USER_REJECTED,
            updated.user_code,
            actor.user_code,
            {"role": updated.user_role},
        )
        return updated
