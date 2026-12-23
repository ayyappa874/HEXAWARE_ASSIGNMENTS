"""Concrete service implementation for course catalog and course-skill mappings."""

from typing import Any, Dict, List, Optional

from dao.interfaces.course_dao_interface import ICourseDAO
from dao.interfaces.enrolment_dao_interface import IEnrolmentDAO
from dao.interfaces.skill_dao_interface import ISkillDAO
from entity.course import Course
from entity.course_skill import CourseSkill
from entity.employee import Employee
from exception.business_rule_exception import BusinessRuleException
from exception.not_found_exception import NotFoundException
from logging_service.activity_log_service import ActivityLogService
from service.interfaces.service_interfaces import ICourseService
from util.constants import (
    OP_COURSE_CREATED,
    OP_COURSE_SKILL_MAPPED,
    OP_COURSE_UPDATED,
    ROLE_LD_ADMIN,
)
from util.security import require_role


class CourseService(ICourseService):
    """Implements FR4 course management and course-skill mapping rules."""

    def __init__(
        self,
        course_dao: ICourseDAO,
        skill_dao: ISkillDAO,
        enrolment_dao: Optional[IEnrolmentDAO] = None,
        activity_log_service: Optional[ActivityLogService] = None,
    ) -> None:
        self._course_dao = course_dao
        self._skill_dao = skill_dao
        self._enrolment_dao = enrolment_dao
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

    def create_course(
        self,
        actor: Employee,
        course_code: str,
        title: str,
        capacity: int,
        description: Optional[str] = None,
    ) -> Course:
        require_role(actor, [ROLE_LD_ADMIN])

        course = Course(
            course_code=course_code,
            title=title,
            capacity=capacity,
            description=description,
        )
        if self._course_dao.get_by_code(course.course_code) is not None:
            raise BusinessRuleException(
                f"Course code '{course.course_code}' already exists."
            )

        created = self._course_dao.create(course)
        self._log(
            OP_COURSE_CREATED,
            created.course_code,
            actor.employee_code,
            {
                "course_id": created.course_id,
                "course_code": created.course_code,
                "title": created.title,
                "capacity": created.capacity,
            },
        )
        return created

    def get_course(self, course_id: int) -> Course:
        course = self._course_dao.get_by_id(course_id)
        if course is None:
            raise NotFoundException(
                f"Course ID {course_id} not found.", entity_name="Course"
            )
        return course

    def list_courses(self, active_only: bool = False) -> List[Course]:
        return self._course_dao.get_all(active_only=active_only)

    def update_course(
        self,
        actor: Employee,
        course_id: int,
        title: Optional[str] = None,
        description: Optional[str] = None,
        capacity: Optional[int] = None,
        is_active: Optional[bool] = None,
    ) -> Course:
        require_role(actor, [ROLE_LD_ADMIN])

        existing = self.get_course(course_id)
        if title is not None:
            existing.title = title
        if description is not None:
            existing.description = description
        if capacity is not None:
            existing.capacity = capacity
            if self._enrolment_dao is not None:
                active_enrolled = self._enrolment_dao.count_active_enrolled(course_id)
                if existing.capacity < active_enrolled:
                    raise BusinessRuleException(
                        f"Cannot reduce capacity to {existing.capacity}; "
                        f"{active_enrolled} employees are currently ENROLLED."
                    )
        if is_active is not None:
            existing.is_active = is_active

        updated = self._course_dao.update(existing)
        self._log(
            OP_COURSE_UPDATED,
            updated.course_code,
            actor.employee_code,
            {
                "course_id": updated.course_id,
                "title": updated.title,
                "capacity": updated.capacity,
                "is_active": updated.is_active,
            },
        )
        return updated

    def map_course_skill(
        self, actor: Employee, course_id: int, skill_id: int
    ) -> CourseSkill:
        require_role(actor, [ROLE_LD_ADMIN])

        course = self.get_course(course_id)
        if self._skill_dao.get_by_id(skill_id) is None:
            raise NotFoundException(f"Skill ID {skill_id} not found.", entity_name="Skill")

        if self._course_dao.get_course_skill(course_id, skill_id) is not None:
            raise BusinessRuleException(
                f"Skill ID {skill_id} is already mapped to Course ID {course_id}. "
                "Duplicate course-skill mappings are not allowed."
            )

        mapping = self._course_dao.add_course_skill(
            CourseSkill(course_id=course_id, skill_id=skill_id)
        )
        self._log(
            OP_COURSE_SKILL_MAPPED,
            f"{course.course_code}:SKL-{skill_id}",
            actor.employee_code,
            {"course_id": course_id, "skill_id": skill_id},
        )
        return mapping

    def get_course_details(self, course_id: int) -> Dict[str, Any]:
        course = self.get_course(course_id)
        availability = self._course_dao.get_course_availability(course_id)
        skills = self._course_dao.get_course_skills(course_id)
        return {
            "course": course,
            "availability": availability,
            "skills": skills,
        }
