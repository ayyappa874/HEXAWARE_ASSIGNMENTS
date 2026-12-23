"""Concrete service implementation for Role and RoleSkillRequirement management."""

from typing import Any, Dict, List, Optional

from dao.interfaces.role_dao_interface import IRoleDAO
from dao.interfaces.skill_dao_interface import ISkillDAO
from entity.employee import Employee
from entity.role import Role
from entity.role_skill_requirement import RoleSkillRequirement
from exception.business_rule_exception import BusinessRuleException
from exception.not_found_exception import NotFoundException
from logging_service.activity_log_service import ActivityLogService
from service.interfaces.service_interfaces import IRoleService
from util.constants import (
    OP_ROLE_CREATED,
    OP_ROLE_SKILL_ASSIGNED,
    OP_ROLE_UPDATED,
    ROLE_LD_ADMIN,
)
from util.security import require_role
from util.validators import validate_skill_level


class RoleService(IRoleService):
    """Implements FR1 role and role-skill requirement operations."""

    def __init__(
        self,
        role_dao: IRoleDAO,
        skill_dao: ISkillDAO,
        activity_log_service: Optional[ActivityLogService] = None,
    ) -> None:
        self._role_dao = role_dao
        self._skill_dao = skill_dao
        self._audit = activity_log_service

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

    def create_role(
        self, actor: Employee, role_name: str, description: Optional[str] = None
    ) -> Role:
        require_role(actor, [ROLE_LD_ADMIN])

        role = Role(role_name=role_name, description=description)
        if self._role_dao.get_by_name(role.role_name) is not None:
            raise BusinessRuleException(f"Role '{role.role_name}' already exists.")

        created = self._role_dao.create(role)
        self._log(
            OP_ROLE_CREATED,
            f"ROLE-{created.role_id}",
            actor.employee_code,
            {"role_id": created.role_id, "role_name": created.role_name},
        )
        return created

    def get_role(self, role_id: int) -> Role:
        role = self._role_dao.get_by_id(role_id)
        if role is None:
            raise NotFoundException(f"Role ID {role_id} not found.", entity_name="Role")
        return role

    def list_roles(self) -> List[Role]:
        return self._role_dao.get_all()

    def update_role(
        self,
        actor: Employee,
        role_id: int,
        role_name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> Role:
        require_role(actor, [ROLE_LD_ADMIN])

        existing = self.get_role(role_id)
        if role_name is not None:
            existing.role_name = role_name
            duplicate = self._role_dao.get_by_name(existing.role_name)
            if duplicate is not None and duplicate.role_id != role_id:
                raise BusinessRuleException(f"Role '{existing.role_name}' already exists.")
        if description is not None:
            existing.description = description

        updated = self._role_dao.update(existing)
        self._log(
            OP_ROLE_UPDATED,
            f"ROLE-{updated.role_id}",
            actor.employee_code,
            {"role_id": updated.role_id, "role_name": updated.role_name},
        )
        return updated

    def add_role_skill_requirement(
        self, actor: Employee, role_id: int, skill_id: int, required_level: int
    ) -> RoleSkillRequirement:
        require_role(actor, [ROLE_LD_ADMIN])
        validate_skill_level(required_level)

        self.get_role(role_id)
        if self._skill_dao.get_by_id(skill_id) is None:
            raise NotFoundException(f"Skill ID {skill_id} not found.", entity_name="Skill")

        if self._role_dao.get_skill_requirement(role_id, skill_id) is not None:
            raise BusinessRuleException(
                f"Skill ID {skill_id} is already mapped to Role ID {role_id}. "
                "Duplicate role-skill mappings are not allowed."
            )

        requirement = RoleSkillRequirement(
            role_id=role_id, skill_id=skill_id, required_level=required_level
        )
        created = self._role_dao.add_skill_requirement(requirement)
        self._log(
            OP_ROLE_SKILL_ASSIGNED,
            f"RSR-{created.requirement_id}",
            actor.employee_code,
            {
                "role_id": role_id,
                "skill_id": skill_id,
                "required_level": required_level,
            },
        )
        return created

    def update_role_skill_requirement(
        self, actor: Employee, role_id: int, skill_id: int, required_level: int
    ) -> RoleSkillRequirement:
        require_role(actor, [ROLE_LD_ADMIN])
        validate_skill_level(required_level)

        existing = self._role_dao.get_skill_requirement(role_id, skill_id)
        if existing is None:
            raise NotFoundException(
                f"No requirement found for Role ID {role_id} and Skill ID {skill_id}.",
                entity_name="RoleSkillRequirement",
            )

        existing.required_level = required_level
        updated = self._role_dao.update_skill_requirement(existing)
        self._log(
            OP_ROLE_SKILL_ASSIGNED,
            f"RSR-{updated.requirement_id}",
            actor.employee_code,
            {
                "role_id": role_id,
                "skill_id": skill_id,
                "required_level": required_level,
                "action": "UPDATED",
            },
        )
        return updated

    def get_role_requirements(self, role_id: int) -> List[Dict[str, Any]]:
        self.get_role(role_id)
        return self._role_dao.get_role_skill_requirements(role_id)
