"""Concrete service implementation for mandatory reports R1, R2, and R3."""

from typing import Any, Dict, List, Optional

from dao.interfaces.course_dao_interface import ICourseDAO
from dao.interfaces.employee_dao_interface import IEmployeeDAO
from dao.interfaces.role_dao_interface import IRoleDAO
from entity.employee import Employee
from exception.business_rule_exception import AuthorizationException
from exception.not_found_exception import NotFoundException
from service.interfaces.service_interfaces import IReportService
from service.interfaces.service_interfaces import ISkillGapService
from util.constants import ROLE_EMPLOYEE, ROLE_LD_ADMIN, ROLE_MANAGER
from util.security import require_role


class ReportService(IReportService):
    """Generates analytical data for R1, R2, and R3 with RBAC enforcement."""

    def __init__(
        self,
        employee_dao: IEmployeeDAO,
        role_dao: IRoleDAO,
        course_dao: ICourseDAO,
        skill_gap_service: ISkillGapService,
    ) -> None:
        self._employee_dao = employee_dao
        self._role_dao = role_dao
        self._course_dao = course_dao
        self._skill_gap_service = skill_gap_service

    def generate_r1_skill_gap_report(
        self, actor: Employee, employee_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """R1: Skill Gap per Employee across permitted employees."""
        if employee_id is not None:
            target = self._employee_dao.get_by_id(employee_id)
            if target is None:
                raise NotFoundException(
                    f"Employee ID {employee_id} not found.", entity_name="Employee"
                )
            employees = [target]
        elif actor.user_role == ROLE_LD_ADMIN:
            employees = self._employee_dao.get_all()
        elif actor.user_role == ROLE_MANAGER and actor.employee_id is not None:
            reports = self._employee_dao.get_by_manager(actor.employee_id)
            employees = [actor, *[e for e in reports if e.employee_id != actor.employee_id]]
        elif actor.user_role == ROLE_EMPLOYEE:
            employees = [actor]
        else:
            raise AuthorizationException("Unable to determine permitted employee scope.")

        rows: List[Dict[str, Any]] = []
        for emp in employees:
            if emp.employee_id is None:
                continue
            gap_summary = self._skill_gap_service.calculate_skill_gap(
                actor=actor, employee_id=emp.employee_id
            )
            for skill_row in gap_summary["skills"]:
                rows.append(
                    {
                        "employee_id": gap_summary["employee_id"],
                        "employee_code": gap_summary["employee_code"],
                        "employee_name": gap_summary["employee_name"],
                        "target_role": gap_summary["target_role"],
                        "skill_name": skill_row["skill_name"],
                        "current_level": skill_row["current_level"],
                        "required_level": skill_row["required_level"],
                        "gap": skill_row["gap"],
                        "total_gap_score": gap_summary["total_gap_score"],
                    }
                )
        return rows

    def generate_r2_course_completion_report(
        self, actor: Employee
    ) -> List[Dict[str, Any]]:
        """R2: Course Completion Rate (Manager and L&D Admin)."""
        require_role(actor, [ROLE_MANAGER, ROLE_LD_ADMIN])
        return self._course_dao.get_course_completion_report()

    def generate_r3_most_required_skills_report(
        self, actor: Employee
    ) -> List[Dict[str, Any]]:
        """R3: Most Required Skills Across Roles (Manager and L&D Admin)."""
        require_role(actor, [ROLE_MANAGER, ROLE_LD_ADMIN])
        return self._role_dao.get_most_required_skills_report()
