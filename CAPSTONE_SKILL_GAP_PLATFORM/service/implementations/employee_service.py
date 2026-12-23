"""Concrete service implementation for employee management, RBAC, and profiles."""

from typing import Any, Dict, List, Optional

from dao.interfaces.employee_dao_interface import IEmployeeDAO
from dao.interfaces.role_dao_interface import IRoleDAO
from dao.interfaces.skill_dao_interface import ISkillDAO
from entity.employee import Employee
from entity.employee_skill import EmployeeSkill
from exception.business_rule_exception import AuthorizationException, BusinessRuleException
from exception.not_found_exception import NotFoundException
from logging_service.activity_log_service import ActivityLogService
from service.interfaces.service_interfaces import IEmployeeService
from util.constants import (
    OP_EMPLOYEE_APPROVED,
    OP_EMPLOYEE_CREATED,
    OP_EMPLOYEE_REJECTED,
    OP_EMPLOYEE_REQUESTED,
    OP_EMPLOYEE_SKILL_UPDATED,
    OP_EMPLOYEE_UPDATED,
    ROLE_EMPLOYEE,
    ROLE_LD_ADMIN,
    ROLE_MANAGER,
)
from util.security import hash_password, require_role, verify_password
from util.validators import validate_non_empty_string, validate_skill_level


class EmployeeService(IEmployeeService):
    """Implements FR2, BR3/BR4 checks, RBAC scoping, and employee audit logging."""

    def __init__(
        self,
        employee_dao: IEmployeeDAO,
        role_dao: IRoleDAO,
        skill_dao: ISkillDAO,
        activity_log_service: Optional[ActivityLogService] = None,
        db_manager: Optional[Any] = None,
    ) -> None:
        self._employee_dao = employee_dao
        self._role_dao = role_dao
        self._skill_dao = skill_dao
        self._audit = activity_log_service
        self._db_manager = db_manager

    def _log(
        self,
        operation_name: str,
        record_id: str,
        performed_by: str,
        details: Dict[str, Any],
    ) -> None:
        if self._audit is not None:
            self._audit.record_operation(
                operation_name=operation_name,
                record_id=record_id,
                performed_by=performed_by,
                details=details,
            )

    def _ensure_can_view_employee(self, actor: Employee, target: Employee) -> None:
        if actor.user_role == ROLE_LD_ADMIN:
            return
        if actor.employee_id == target.employee_id:
            return
        if actor.user_role == ROLE_MANAGER and target.manager_id == actor.employee_id:
            return
        raise AuthorizationException(
            f"Access denied: {actor.user_role} '{actor.employee_code}' cannot view "
            f"profile of {target.employee_code}."
        )

    def authenticate(self, identifier: str, plain_password: str) -> Employee:
        clean_id = validate_non_empty_string(identifier, "Login identifier", 150)
        validate_non_empty_string(plain_password, "Password", 128)

        employee = (
            self._employee_dao.get_by_email(clean_id)
            if "@" in clean_id
            else self._employee_dao.get_by_code(clean_id)
        )
        if employee is None or not verify_password(plain_password, employee.password_hash):
            raise AuthorizationException("Invalid login credentials.")
        if not employee.is_active:
            raise AuthorizationException("Account is inactive. Contact L&D Admin.")
        return employee

    def register_employee(
        self,
        actor: Employee,
        employee_code: str,
        full_name: str,
        email: str,
        plain_password: str,
        role_id: int,
        user_role: str = ROLE_EMPLOYEE,
        manager_id: Optional[int] = None,
    ) -> Employee:
        require_role(actor, [ROLE_LD_ADMIN])

        if self._role_dao.get_by_id(role_id) is None:
            raise NotFoundException(f"Role ID {role_id} not found.", entity_name="Role")

        if manager_id is not None:
            manager = self._employee_dao.get_by_id(manager_id)
            if manager is None:
                raise NotFoundException(
                    f"Manager Employee ID {manager_id} not found.", entity_name="Employee"
                )

        if self._employee_dao.get_by_code(employee_code) is not None:
            raise BusinessRuleException(
                f"Employee code '{employee_code.strip().upper()}' already exists."
            )
        if self._employee_dao.get_by_email(email) is not None:
            raise BusinessRuleException(
                f"Employee email '{email.strip().lower()}' already exists."
            )

        password_hash = hash_password(plain_password)
        new_employee = Employee(
            employee_code=employee_code,
            full_name=full_name,
            email=email,
            password_hash=password_hash,
            role_id=role_id,
            user_role=user_role,
            manager_id=manager_id,
        )
        created = self._employee_dao.create(new_employee)
        self._log(
            OP_EMPLOYEE_CREATED,
            created.employee_code,
            actor.employee_code,
            {
                "employee_id": created.employee_id,
                "employee_code": created.employee_code,
                "user_role": created.user_role,
                "role_id": created.role_id,
            },
        )
        return created

    def get_employee_details(
        self, actor: Employee, employee_id: int
    ) -> Dict[str, Any]:
        target = self._employee_dao.get_by_id(employee_id)
        if target is None:
            raise NotFoundException(
                f"Employee ID {employee_id} not found.", entity_name="Employee"
            )
        self._ensure_can_view_employee(actor, target)
        details = self._employee_dao.get_profile_details(employee_id)
        if details is None:
            raise NotFoundException(
                f"Employee ID {employee_id} not found.", entity_name="Employee"
            )
        return details

    def list_accessible_employees(self, actor: Employee) -> List[Employee]:
        if actor.user_role == ROLE_LD_ADMIN:
            return self._employee_dao.get_all()
        if actor.user_role == ROLE_MANAGER and actor.employee_id is not None:
            reports = self._employee_dao.get_by_manager(actor.employee_id)
            return [actor, *[emp for emp in reports if emp.employee_id != actor.employee_id]]
        return [actor]

    def update_employee(
        self,
        actor: Employee,
        employee_id: int,
        full_name: Optional[str] = None,
        email: Optional[str] = None,
        role_id: Optional[int] = None,
        user_role: Optional[str] = None,
        manager_id: Optional[int] = None,
        is_active: Optional[bool] = None,
    ) -> Employee:
        require_role(actor, [ROLE_LD_ADMIN])

        existing = self._employee_dao.get_by_id(employee_id)
        if existing is None:
            raise NotFoundException(
                f"Employee ID {employee_id} not found.", entity_name="Employee"
            )

        if full_name is not None:
            existing.full_name = full_name
        if email is not None:
            other = self._employee_dao.get_by_email(email)
            if other is not None and other.employee_id != employee_id:
                raise BusinessRuleException(f"Email '{email}' is already in use.")
            existing.email = email
        if role_id is not None:
            if self._role_dao.get_by_id(role_id) is None:
                raise NotFoundException(f"Role ID {role_id} not found.", entity_name="Role")
            existing.role_id = role_id
        if user_role is not None:
            existing.user_role = user_role
        if manager_id is not None:
            if self._employee_dao.get_by_id(manager_id) is None:
                raise NotFoundException(
                    f"Manager Employee ID {manager_id} not found.", entity_name="Employee"
                )
            existing.manager_id = manager_id
        if is_active is not None:
            existing.is_active = is_active

        updated = self._employee_dao.update(existing)
        self._log(
            OP_EMPLOYEE_UPDATED,
            updated.employee_code,
            actor.employee_code,
            {
                "employee_id": updated.employee_id,
                "role_id": updated.role_id,
                "user_role": updated.user_role,
                "is_active": updated.is_active,
            },
        )
        return updated

    def assign_role(
        self, actor: Employee, employee_id: int, role_id: int
    ) -> Employee:
        return self.update_employee(actor=actor, employee_id=employee_id, role_id=role_id)

    def add_employee_skill(
        self, actor: Employee, employee_id: int, skill_id: int, level: int
    ) -> EmployeeSkill:
        require_role(actor, [ROLE_LD_ADMIN])
        validate_skill_level(level)

        emp = self._employee_dao.get_by_id(employee_id)
        if emp is None:
            raise NotFoundException(
                f"Employee ID {employee_id} not found.", entity_name="Employee"
            )
        if self._skill_dao.get_by_id(skill_id) is None:
            raise NotFoundException(f"Skill ID {skill_id} not found.", entity_name="Skill")

        existing = self._employee_dao.get_employee_skill(employee_id, skill_id)
        if existing is not None:
            raise BusinessRuleException(
                f"Employee ID {employee_id} already has Skill ID {skill_id}. "
                "Use update_employee_skill instead."
            )

        saved = self._employee_dao.upsert_employee_skill(
            EmployeeSkill(employee_id=employee_id, skill_id=skill_id, current_level=level)
        )
        self._log(
            OP_EMPLOYEE_SKILL_UPDATED,
            emp.employee_code,
            actor.employee_code,
            {
                "employee_id": employee_id,
                "skill_id": skill_id,
                "previous_level": 0,
                "new_level": saved.current_level,
                "reason": "BASELINE_PROFILE_ADDED",
            },
        )
        return saved

    def update_employee_skill(
        self, actor: Employee, employee_id: int, skill_id: int, new_level: int
    ) -> EmployeeSkill:
        require_role(actor, [ROLE_LD_ADMIN])
        validated_level = validate_skill_level(new_level)

        emp = self._employee_dao.get_by_id(employee_id)
        if emp is None:
            raise NotFoundException(
                f"Employee ID {employee_id} not found.", entity_name="Employee"
            )
        if self._skill_dao.get_by_id(skill_id) is None:
            raise NotFoundException(f"Skill ID {skill_id} not found.", entity_name="Skill")

        existing = self._employee_dao.get_employee_skill(employee_id, skill_id)
        if existing is None:
            raise NotFoundException(
                f"Employee ID {employee_id} does not yet hold Skill ID {skill_id}.",
                entity_name="EmployeeSkill",
            )

        # BR3: Skill levels may increase ONLY after completing a mapped course
        if validated_level > existing.current_level:
            raise BusinessRuleException(
                "BR3 violation: Employee skill proficiency may increase only after "
                "successful completion of a course mapped to that skill.",
                error_code="BR3_COURSE_COMPLETION_REQUIRED",
            )

        previous_level = existing.current_level
        existing.current_level = validated_level
        saved = self._employee_dao.upsert_employee_skill(existing)
        self._log(
            OP_EMPLOYEE_SKILL_UPDATED,
            emp.employee_code,
            actor.employee_code,
            {
                "employee_id": employee_id,
                "skill_id": skill_id,
                "previous_level": previous_level,
                "new_level": saved.current_level,
                "reason": "ADMIN_CALIBRATION",
            },
        )
        return saved

    def get_employee_skills(
        self, actor: Employee, employee_id: int
    ) -> List[Dict[str, Any]]:
        target = self._employee_dao.get_by_id(employee_id)
        if target is None:
            raise NotFoundException(
                f"Employee ID {employee_id} not found.", entity_name="Employee"
            )
        self._ensure_can_view_employee(actor, target)
        return self._employee_dao.get_employee_skills(employee_id)

    def submit_employee_request(
        self,
        employee_code: str,
        full_name: str,
        email: str,
        plain_password: str,
        role_id: int,
        user_role: str = ROLE_EMPLOYEE,
        manager_id: Optional[int] = None,
        requested_by: str = "SELF",
    ) -> Dict[str, Any]:
        """Stage a new employee request in PendingEmployee until L&D Admin approves."""
        if self._role_dao.get_by_id(role_id) is None:
            raise NotFoundException(f"Role ID {role_id} not found.", entity_name="Role")

        if manager_id is not None and self._employee_dao.get_by_id(manager_id) is None:
            raise NotFoundException(
                f"Manager Employee ID {manager_id} not found.", entity_name="Employee"
            )

        # Self-service or non-admin requests always enter as EMPLOYEE role
        effective_user_role = ROLE_EMPLOYEE if requested_by == "SELF" else user_role
        password_hash = hash_password(plain_password)
        staged = Employee(
            employee_code=employee_code,
            full_name=full_name,
            email=email,
            password_hash=password_hash,
            role_id=role_id,
            user_role=effective_user_role,
            manager_id=manager_id,
        )

        if self._employee_dao.get_by_code(staged.employee_code) is not None:
            raise BusinessRuleException(
                f"Employee code '{staged.employee_code}' already exists."
            )
        if self._employee_dao.get_by_email(staged.email) is not None:
            raise BusinessRuleException(
                f"Employee email '{staged.email}' already exists."
            )
        if self._employee_dao.has_pending_code_or_email(staged.employee_code, staged.email):
            raise BusinessRuleException(
                "A pending approval request already exists for this Employee Code or Email."
            )

        request = self._employee_dao.create_pending_request(staged, requested_by=requested_by)
        self._log(
            OP_EMPLOYEE_REQUESTED,
            f"REQ-{request['request_id']}",
            requested_by,
            {
                "request_id": request["request_id"],
                "employee_code": request["employee_code"],
                "email": request["email"],
                "status": request["status"],
            },
        )
        return request

    def list_pending_employee_requests(self, actor: Employee) -> List[Dict[str, Any]]:
        require_role(actor, [ROLE_LD_ADMIN])
        return self._employee_dao.get_pending_requests(status="PENDING")

    def approve_employee_request(self, actor: Employee, request_id: int) -> Employee:
        require_role(actor, [ROLE_LD_ADMIN])
        assert actor.employee_id is not None

        def _execute(cursor: Optional[Any] = None) -> Employee:
            req = self._employee_dao.get_pending_request_by_id(request_id, cursor=cursor)
            if req is None:
                raise NotFoundException(
                    f"Pending request ID {request_id} not found.",
                    entity_name="PendingEmployee",
                )
            if req["status"] != "PENDING":
                raise BusinessRuleException(
                    f"Request ID {request_id} is already '{req['status']}'."
                )
            if self._employee_dao.get_by_code(req["employee_code"]) is not None:
                raise BusinessRuleException(
                    f"Employee code '{req['employee_code']}' already exists."
                )
            if self._employee_dao.get_by_email(req["email"]) is not None:
                raise BusinessRuleException(
                    f"Employee email '{req['email']}' already exists."
                )

            new_emp = Employee(
                employee_code=req["employee_code"],
                full_name=req["full_name"],
                email=req["email"],
                password_hash=req["password_hash"],
                role_id=req["role_id"],
                user_role=req["user_role"],
                manager_id=req["manager_id"],
            )
            created = self._employee_dao.create(new_emp, cursor=cursor)
            self._employee_dao.update_pending_request_status(
                request_id, "APPROVED", actor.employee_id, cursor=cursor
            )
            return created

        if self._db_manager is not None:
            with self._db_manager.transaction() as (_, cursor):
                created = _execute(cursor=cursor)
        else:
            created = _execute(cursor=None)

        self._log(
            OP_EMPLOYEE_APPROVED,
            f"REQ-{request_id}",
            actor.employee_code,
            {
                "request_id": request_id,
                "employee_id": created.employee_id,
                "employee_code": created.employee_code,
            },
        )
        self._log(
            OP_EMPLOYEE_CREATED,
            created.employee_code,
            actor.employee_code,
            {
                "employee_id": created.employee_id,
                "employee_code": created.employee_code,
                "user_role": created.user_role,
                "role_id": created.role_id,
                "approved_from_request": request_id,
            },
        )
        return created

    def reject_employee_request(
        self, actor: Employee, request_id: int
    ) -> Dict[str, Any]:
        require_role(actor, [ROLE_LD_ADMIN])
        assert actor.employee_id is not None

        req = self._employee_dao.get_pending_request_by_id(request_id)
        if req is None:
            raise NotFoundException(
                f"Pending request ID {request_id} not found.",
                entity_name="PendingEmployee",
            )
        if req["status"] != "PENDING":
            raise BusinessRuleException(
                f"Request ID {request_id} is already '{req['status']}'."
            )

        rejected = self._employee_dao.update_pending_request_status(
            request_id, "REJECTED", actor.employee_id
        )
        self._log(
            OP_EMPLOYEE_REJECTED,
            f"REQ-{request_id}",
            actor.employee_code,
            {
                "request_id": request_id,
                "employee_code": rejected["employee_code"],
                "status": "REJECTED",
            },
        )
        return rejected
