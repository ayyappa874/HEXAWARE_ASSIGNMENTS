"""Concrete service implementation for FR3 skill-gap calculation & course advice."""

from typing import Any, Dict, List, Optional

from dao.interfaces.course_dao_interface import ICourseDAO
from dao.interfaces.employee_dao_interface import IEmployeeDAO
from dao.interfaces.role_dao_interface import IRoleDAO
from entity.employee import Employee
from exception.business_rule_exception import AuthorizationException
from exception.not_found_exception import NotFoundException
from logging_service.activity_log_service import ActivityLogService
from service.interfaces.service_interfaces import ISkillGapService
from util.constants import OP_SKILL_GAP_CALCULATED, ROLE_LD_ADMIN, ROLE_MANAGER


class SkillGapService(ISkillGapService):
    """Computes employee-to-target-role skill gaps and recommends upskilling courses."""

    def __init__(
        self,
        employee_dao: IEmployeeDAO,
        role_dao: IRoleDAO,
        course_dao: ICourseDAO,
        activity_log_service: Optional[ActivityLogService] = None,
    ) -> None:
        self._employee_dao = employee_dao
        self._role_dao = role_dao
        self._course_dao = course_dao
        self._audit = activity_log_service

    def _ensure_can_analyse(self, actor: Employee, target: Employee) -> None:
        if actor.user_role == ROLE_LD_ADMIN:
            return
        if actor.employee_id == target.employee_id:
            return
        if actor.user_role == ROLE_MANAGER and target.manager_id == actor.employee_id:
            return
        raise AuthorizationException(
            f"Access denied: {actor.user_role} '{actor.employee_code}' cannot analyse "
            f"skill gaps for {target.employee_code}."
        )

    def calculate_skill_gap(
        self,
        actor: Employee,
        employee_id: int,
        target_role_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        employee = self._employee_dao.get_by_id(employee_id)
        if employee is None:
            raise NotFoundException(
                f"Employee ID {employee_id} not found.", entity_name="Employee"
            )
        self._ensure_can_analyse(actor, employee)

        current_role = self._role_dao.get_by_id(employee.role_id)
        if current_role is None:
            raise NotFoundException(
                f"Current Role ID {employee.role_id} not found.", entity_name="Role"
            )

        effective_target_role_id = (
            target_role_id if target_role_id is not None else employee.role_id
        )
        target_role = self._role_dao.get_by_id(effective_target_role_id)
        if target_role is None:
            raise NotFoundException(
                f"Target Role ID {effective_target_role_id} not found.",
                entity_name="Role",
            )

        requirements = self._role_dao.get_role_skill_requirements(effective_target_role_id)
        held_skills = self._employee_dao.get_employee_skills(employee_id)
        held_map: Dict[int, int] = {
            int(item["skill_id"]): int(item["current_level"]) for item in held_skills
        }

        skill_gaps: List[Dict[str, Any]] = []
        missing_skills: List[str] = []
        weak_or_missing_skill_ids: List[int] = []
        total_gap_score = 0

        for req in requirements:
            skill_id = int(req["skill_id"])
            skill_name = str(req["skill_name"])
            required_level = int(req["required_level"])
            current_level = held_map.get(skill_id, 0)
            is_missing = skill_id not in held_map

            # FR3: Clamp negative differences to 0 so strengths never hide gaps
            raw_diff = required_level - current_level
            gap = raw_diff if raw_diff > 0 else 0

            if is_missing:
                missing_skills.append(skill_name)
            if gap > 0:
                weak_or_missing_skill_ids.append(skill_id)
                total_gap_score += gap

            skill_gaps.append(
                {
                    "skill_id": skill_id,
                    "skill_name": skill_name,
                    "category": req["category"],
                    "current_level": current_level,
                    "required_level": required_level,
                    "gap": gap,
                    "is_missing": is_missing,
                }
            )

        recommended_courses = self._course_dao.get_courses_for_skill_ids(
            weak_or_missing_skill_ids
        )

        report: Dict[str, Any] = {
            "employee_id": employee.employee_id,
            "employee_code": employee.employee_code,
            "employee_name": employee.full_name,
            "email": employee.email,
            "current_role": current_role.role_name,
            "target_role_id": target_role.role_id,
            "target_role": target_role.role_name,
            "skills": skill_gaps,
            "missing_skills": missing_skills,
            "total_gap_score": total_gap_score,
            "recommended_courses": recommended_courses,
        }

        if self._audit is not None:
            self._audit.record_operation(
                operation_name=OP_SKILL_GAP_CALCULATED,
                record_id=f"{employee.employee_code}:ROLE-{target_role.role_id}",
                performed_by=actor.employee_code,
                details={
                    "employee_id": employee.employee_id,
                    "target_role_id": target_role.role_id,
                    "total_gap_score": total_gap_score,
                    "missing_skill_count": len(missing_skills),
                },
            )

        return report
