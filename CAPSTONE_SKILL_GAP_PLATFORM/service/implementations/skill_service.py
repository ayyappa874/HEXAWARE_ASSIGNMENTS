"""Concrete service implementation for Skill catalog management."""

from typing import Any, Dict, List, Optional

from dao.interfaces.skill_dao_interface import ISkillDAO
from entity.employee import Employee
from entity.skill import Skill
from exception.business_rule_exception import BusinessRuleException
from exception.not_found_exception import NotFoundException
from logging_service.activity_log_service import ActivityLogService
from service.interfaces.service_interfaces import ISkillService
from util.constants import OP_SKILL_CREATED, OP_SKILL_UPDATED, ROLE_LD_ADMIN
from util.security import require_role


class SkillService(ISkillService):
    """Implements FR1 skill catalog management operations."""

    def __init__(
        self,
        skill_dao: ISkillDAO,
        activity_log_service: Optional[ActivityLogService] = None,
    ) -> None:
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

    def create_skill(
        self,
        actor: Employee,
        skill_name: str,
        category: str,
        description: Optional[str] = None,
    ) -> Skill:
        require_role(actor, [ROLE_LD_ADMIN])

        skill = Skill(skill_name=skill_name, category=category, description=description)
        if self._skill_dao.get_by_name(skill.skill_name) is not None:
            raise BusinessRuleException(f"Skill '{skill.skill_name}' already exists.")

        created = self._skill_dao.create(skill)
        self._log(
            OP_SKILL_CREATED,
            f"SKL-{created.skill_id}",
            actor.employee_code,
            {
                "skill_id": created.skill_id,
                "skill_name": created.skill_name,
                "category": created.category,
            },
        )
        return created

    def get_skill(self, skill_id: int) -> Skill:
        skill = self._skill_dao.get_by_id(skill_id)
        if skill is None:
            raise NotFoundException(f"Skill ID {skill_id} not found.", entity_name="Skill")
        return skill

    def list_skills(self) -> List[Skill]:
        return self._skill_dao.get_all()

    def update_skill(
        self,
        actor: Employee,
        skill_id: int,
        skill_name: Optional[str] = None,
        category: Optional[str] = None,
        description: Optional[str] = None,
    ) -> Skill:
        require_role(actor, [ROLE_LD_ADMIN])

        existing = self.get_skill(skill_id)
        if skill_name is not None:
            existing.skill_name = skill_name
            duplicate = self._skill_dao.get_by_name(existing.skill_name)
            if duplicate is not None and duplicate.skill_id != skill_id:
                raise BusinessRuleException(f"Skill '{existing.skill_name}' already exists.")
        if category is not None:
            existing.category = category
        if description is not None:
            existing.description = description

        updated = self._skill_dao.update(existing)
        self._log(
            OP_SKILL_UPDATED,
            f"SKL-{updated.skill_id}",
            actor.employee_code,
            {
                "skill_id": updated.skill_id,
                "skill_name": updated.skill_name,
                "category": updated.category,
            },
        )
        return updated
