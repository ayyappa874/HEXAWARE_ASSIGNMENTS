"""Concrete service implementation for course enrolment, waitlists, and completion."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from dao.interfaces.course_dao_interface import ICourseDAO
from dao.interfaces.employee_dao_interface import IEmployeeDAO
from dao.interfaces.enrolment_dao_interface import IEnrolmentDAO
from entity.employee import Employee
from entity.employee_skill import EmployeeSkill
from entity.enrolment import Enrolment
from exception.business_rule_exception import AuthorizationException, BusinessRuleException
from exception.course_full_exception import CourseFullException
from exception.duplicate_enrolment_exception import DuplicateEnrolmentException
from exception.not_found_exception import NotFoundException
from logging_service.activity_log_service import ActivityLogService
from service.interfaces.service_interfaces import IEnrolmentService
from util.constants import (
    MAX_SKILL_LEVEL,
    OP_COURSE_COMPLETED,
    OP_COURSE_ENROLLED,
    OP_COURSE_WAITLISTED,
    OP_ENROLMENT_DROPPED,
    OP_SKILL_LEVEL_INCREASED,
    OP_WAITLIST_PROMOTED,
    ROLE_LD_ADMIN,
    ROLE_MANAGER,
    SKILL_INCREMENT_ON_COMPLETION,
    STATUS_COMPLETED,
    STATUS_DROPPED,
    STATUS_ENROLLED,
    STATUS_WAITLISTED,
)
from util.db_connection import SQLServerConnectionManager
from util.security import require_role


class EnrolmentService(IEnrolmentService):
    """Implements FR4, FR5, BR1–BR4, lifecycle rules, and atomic SQL transactions."""

    def __init__(
        self,
        db_manager: SQLServerConnectionManager,
        enrolment_dao: IEnrolmentDAO,
        course_dao: ICourseDAO,
        employee_dao: IEmployeeDAO,
        activity_log_service: Optional[ActivityLogService] = None,
    ) -> None:
        self._db_manager = db_manager
        self._enrolment_dao = enrolment_dao
        self._course_dao = course_dao
        self._employee_dao = employee_dao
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

    def _ensure_can_act_for_employee(self, actor: Employee, employee_id: int) -> None:
        if actor.user_role == ROLE_LD_ADMIN or actor.employee_id == employee_id:
            return
        raise AuthorizationException(
            f"Access denied: {actor.user_role} '{actor.employee_code}' cannot manage "
            f"enrolments for Employee ID {employee_id}."
        )

    def enrol_employee(
        self, actor: Employee, employee_id: int, course_id: int
    ) -> Enrolment:
        self._ensure_can_act_for_employee(actor, employee_id)

        employee = self._employee_dao.get_by_id(employee_id)
        if employee is None:
            raise NotFoundException(
                f"Employee ID {employee_id} not found.", entity_name="Employee"
            )

        with self._db_manager.transaction(isolation_level="SERIALIZABLE") as (_, cursor):
            course = self._course_dao.get_by_id(
                course_id, cursor=cursor, lock_for_update=True
            )
            if course is None:
                raise NotFoundException(
                    f"Course ID {course_id} not found.", entity_name="Course"
                )
            if not course.is_active:
                raise BusinessRuleException(
                    f"Course '{course.course_code}' is inactive and not open for enrolment."
                )

            # BR2: Prevent duplicate enrolment for the same employee and course
            existing = self._enrolment_dao.get_by_employee_and_course(
                employee_id, course_id, cursor=cursor
            )
            if existing is not None:
                raise DuplicateEnrolmentException(employee_id, course_id)

            active_count = self._enrolment_dao.count_active_enrolled(
                course_id, cursor=cursor, lock_for_update=True
            )

            # BR1: Assign WAITLISTED when course has no available seats
            target_status = (
                STATUS_ENROLLED
                if active_count < course.capacity
                else STATUS_WAITLISTED
            )
            created = self._enrolment_dao.create(
                Enrolment(
                    employee_id=employee_id,
                    course_id=course_id,
                    status=target_status,
                ),
                cursor=cursor,
            )

        op_name = (
            OP_COURSE_ENROLLED
            if created.status == STATUS_ENROLLED
            else OP_COURSE_WAITLISTED
        )
        self._log(
            op_name,
            f"ENR-{created.enrolment_id}",
            actor.employee_code,
            {
                "enrolment_id": created.enrolment_id,
                "employee_id": employee_id,
                "course_id": course_id,
                "status": created.status,
            },
        )
        return created

    def drop_enrolment(
        self, actor: Employee, enrolment_id: int
    ) -> Dict[str, Any]:
        promoted_enrolment: Optional[Enrolment] = None

        with self._db_manager.transaction(isolation_level="SERIALIZABLE") as (_, cursor):
            enrolment = self._enrolment_dao.get_by_id(enrolment_id, cursor=cursor)
            if enrolment is None:
                raise NotFoundException(
                    f"Enrolment ID {enrolment_id} not found.", entity_name="Enrolment"
                )

            self._ensure_can_act_for_employee(actor, enrolment.employee_id)

            if not enrolment.can_transition_to(STATUS_DROPPED):
                raise BusinessRuleException(
                    f"Cannot drop enrolment in '{enrolment.status}' status."
                )

            was_enrolled = enrolment.status == STATUS_ENROLLED
            dropped = self._enrolment_dao.update_status(
                enrolment_id, STATUS_DROPPED, completed_at=None, cursor=cursor
            )

            # FIFO waitlist promotion when an active ENROLLED seat is freed
            if was_enrolled:
                course = self._course_dao.get_by_id(
                    enrolment.course_id, cursor=cursor, lock_for_update=True
                )
                if course is not None:
                    active_count = self._enrolment_dao.count_active_enrolled(
                        course.course_id, cursor=cursor, lock_for_update=True
                    )
                    if active_count < course.capacity:
                        candidate = self._enrolment_dao.get_earliest_waitlisted(
                            course.course_id, cursor=cursor
                        )
                        if candidate is not None and candidate.enrolment_id is not None:
                            promoted_enrolment = self._enrolment_dao.update_status(
                                candidate.enrolment_id,
                                STATUS_ENROLLED,
                                completed_at=None,
                                cursor=cursor,
                            )

        self._log(
            OP_ENROLMENT_DROPPED,
            f"ENR-{dropped.enrolment_id}",
            actor.employee_code,
            {
                "enrolment_id": dropped.enrolment_id,
                "employee_id": dropped.employee_id,
                "course_id": dropped.course_id,
                "status": dropped.status,
            },
        )
        if promoted_enrolment is not None:
            self._log(
                OP_WAITLIST_PROMOTED,
                f"ENR-{promoted_enrolment.enrolment_id}",
                actor.employee_code,
                {
                    "enrolment_id": promoted_enrolment.enrolment_id,
                    "employee_id": promoted_enrolment.employee_id,
                    "course_id": promoted_enrolment.course_id,
                    "status": promoted_enrolment.status,
                    "trigger": "SEAT_FREED_BY_DROP",
                },
            )

        return {
            "dropped": dropped,
            "promoted": promoted_enrolment,
        }

    def promote_waitlisted_employee(
        self, actor: Employee, course_id: int
    ) -> Enrolment:
        require_role(actor, [ROLE_LD_ADMIN])

        with self._db_manager.transaction(isolation_level="SERIALIZABLE") as (_, cursor):
            course = self._course_dao.get_by_id(
                course_id, cursor=cursor, lock_for_update=True
            )
            if course is None:
                raise NotFoundException(
                    f"Course ID {course_id} not found.", entity_name="Course"
                )

            active_count = self._enrolment_dao.count_active_enrolled(
                course_id, cursor=cursor, lock_for_update=True
            )
            if active_count >= course.capacity:
                raise CourseFullException(course_id)

            candidate = self._enrolment_dao.get_earliest_waitlisted(
                course_id, cursor=cursor
            )
            if candidate is None or candidate.enrolment_id is None:
                raise NotFoundException(
                    f"No waitlisted employees found for Course ID {course_id}.",
                    entity_name="Enrolment",
                )
            if not candidate.can_transition_to(STATUS_ENROLLED):
                raise BusinessRuleException(
                    f"Invalid promotion from '{candidate.status}'."
                )

            promoted = self._enrolment_dao.update_status(
                candidate.enrolment_id, STATUS_ENROLLED, completed_at=None, cursor=cursor
            )

        self._log(
            OP_WAITLIST_PROMOTED,
            f"ENR-{promoted.enrolment_id}",
            actor.employee_code,
            {
                "enrolment_id": promoted.enrolment_id,
                "employee_id": promoted.employee_id,
                "course_id": promoted.course_id,
                "status": promoted.status,
                "trigger": "MANUAL_ADMIN_PROMOTION",
            },
        )
        return promoted

    def complete_course(
        self, actor: Employee, enrolment_id: int
    ) -> Dict[str, Any]:
        require_role(actor, [ROLE_LD_ADMIN])

        skill_updates: List[Dict[str, Any]] = []
        completion_time = datetime.now(timezone.utc)

        with self._db_manager.transaction() as (_, cursor):
            enrolment = self._enrolment_dao.get_by_id(enrolment_id, cursor=cursor)
            if enrolment is None:
                raise NotFoundException(
                    f"Enrolment ID {enrolment_id} not found.", entity_name="Enrolment"
                )

            # Prevent completing WAITLISTED, DROPPED, or already COMPLETED enrolments
            if not enrolment.can_transition_to(STATUS_COMPLETED):
                raise BusinessRuleException(
                    f"Enrolment ID {enrolment_id} has status '{enrolment.status}'. "
                    "Only ENROLLED courses can be marked COMPLETED."
                )

            completed = self._enrolment_dao.update_status(
                enrolment_id,
                STATUS_COMPLETED,
                completed_at=completion_time,
                cursor=cursor,
            )

            # FR5 & BR3 & BR4: Increase mapped employee skills (capped at MAX_SKILL_LEVEL = 5)
            course_skills = self._course_dao.get_course_skills(
                enrolment.course_id, cursor=cursor
            )
            for cs in course_skills:
                skill_id = int(cs["skill_id"])
                skill_name = str(cs["skill_name"])
                existing_skill = self._employee_dao.get_employee_skill(
                    enrolment.employee_id, skill_id, cursor=cursor
                )
                previous_level = existing_skill.current_level if existing_skill else 0
                new_level = min(
                    MAX_SKILL_LEVEL, previous_level + SKILL_INCREMENT_ON_COMPLETION
                )

                if new_level > previous_level:
                    self._employee_dao.upsert_employee_skill(
                        EmployeeSkill(
                            employee_id=enrolment.employee_id,
                            skill_id=skill_id,
                            current_level=new_level,
                        ),
                        cursor=cursor,
                    )

                skill_updates.append(
                    {
                        "skill_id": skill_id,
                        "skill_name": skill_name,
                        "previous_level": previous_level,
                        "new_level": new_level,
                        "increased": new_level > previous_level,
                    }
                )

        # Log only after SQL transaction commits successfully
        self._log(
            OP_COURSE_COMPLETED,
            f"ENR-{completed.enrolment_id}",
            actor.employee_code,
            {
                "enrolment_id": completed.enrolment_id,
                "employee_id": completed.employee_id,
                "course_id": completed.course_id,
                "status": completed.status,
                "skills_processed": len(skill_updates),
            },
        )
        for update in skill_updates:
            if update["increased"]:
                self._log(
                    OP_SKILL_LEVEL_INCREASED,
                    f"EMP-{completed.employee_id}:SKL-{update['skill_id']}",
                    actor.employee_code,
                    {
                        "employee_id": completed.employee_id,
                        "course_id": completed.course_id,
                        "skill_id": update["skill_id"],
                        "skill_name": update["skill_name"],
                        "previous_level": update["previous_level"],
                        "updated_level": update["new_level"],
                    },
                )

        return {
            "enrolment": completed,
            "skill_updates": skill_updates,
        }

    def get_employee_enrolments(
        self, actor: Employee, employee_id: int
    ) -> List[Dict[str, Any]]:
        target = self._employee_dao.get_by_id(employee_id)
        if target is None:
            raise NotFoundException(
                f"Employee ID {employee_id} not found.", entity_name="Employee"
            )
        if not (
            actor.user_role == ROLE_LD_ADMIN
            or actor.employee_id == employee_id
            or (actor.user_role == ROLE_MANAGER and target.manager_id == actor.employee_id)
        ):
            raise AuthorizationException(
                f"Access denied: cannot view enrolments for {target.employee_code}."
            )
        return self._enrolment_dao.get_by_employee(employee_id)

    def get_waitlists(
        self, actor: Employee, course_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        require_role(actor, [ROLE_LD_ADMIN])
        if course_id is not None and self._course_dao.get_by_id(course_id) is None:
            raise NotFoundException(
                f"Course ID {course_id} not found.", entity_name="Course"
            )
        return self._enrolment_dao.get_waitlisted_by_course(course_id=course_id)

    def get_team_learning_progress(
        self, actor: Employee, manager_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        require_role(actor, [ROLE_MANAGER, ROLE_LD_ADMIN])
        target_mgr_id = manager_id if manager_id is not None else actor.employee_id
        if target_mgr_id is None:
            raise NotFoundException("Manager ID not provided.", entity_name="Employee")
        if actor.user_role == ROLE_MANAGER and target_mgr_id != actor.employee_id:
            raise AuthorizationException(
                "Managers may only view learning progress for their own team."
            )
        return self._enrolment_dao.get_team_learning_progress(target_mgr_id)
