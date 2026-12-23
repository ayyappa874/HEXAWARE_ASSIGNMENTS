"""Business rule and lifecycle tests covering TC07, TC10, TC11, and FIFO waitlist promotion."""

import pytest

from entity.enrolment import Enrolment
from exception import (
    BusinessRuleException,
    CourseFullException,
    DuplicateEnrolmentException,
)
from util.constants import STATUS_COMPLETED, STATUS_DROPPED, STATUS_ENROLLED, STATUS_WAITLISTED


def test_tc07_duplicate_enrolment_rejected(platform_env) -> None:
    """TC07 (BR2): Enrolling the same employee in the same course twice raises DuplicateEnrolmentException."""
    emp1 = platform_env["emp1"]
    c1 = platform_env["courses"]["c1"]
    enr_svc = platform_env["services"]["enrolment"]

    enr_svc.enrol_employee(emp1, emp1.employee_id, c1.course_id)
    with pytest.raises(DuplicateEnrolmentException):
        enr_svc.enrol_employee(emp1, emp1.employee_id, c1.course_id)


def test_tc10_skill_cannot_increase_without_course_completion(platform_env) -> None:
    """TC10 (BR3): Direct skill level increase without completing a mapped course is blocked."""
    admin = platform_env["admin"]
    emp1 = platform_env["emp1"]  # Python currently level 3
    python_skill = platform_env["skills"]["python"]
    emp_svc = platform_env["services"]["employee"]

    with pytest.raises(BusinessRuleException) as exc_info:
        emp_svc.update_employee_skill(admin, emp1.employee_id, python_skill.skill_id, 4)

    assert "BR3" in exc_info.value.message


def test_tc11_enrolment_lifecycle_and_fifo_promotion(platform_env) -> None:
    """TC11: Enforces valid state transitions, blocks full-course promotion, and promotes FIFO on drop."""
    admin = platform_env["admin"]
    emp1 = platform_env["emp1"]
    emp2 = platform_env["emp2"]
    manager = platform_env["manager"]
    c1 = platform_env["courses"]["c1"]  # Capacity 1
    enr_svc = platform_env["services"]["enrolment"]

    # Entity transition checks
    wait_entity = Enrolment(1, 1, STATUS_WAITLISTED)
    assert wait_entity.can_transition_to(STATUS_ENROLLED) is True
    assert wait_entity.can_transition_to(STATUS_COMPLETED) is False

    # Fill c1 (emp1=ENROLLED, emp2=WAITLISTED #1, manager=WAITLISTED #2)
    enr1 = enr_svc.enrol_employee(emp1, emp1.employee_id, c1.course_id)
    enr2 = enr_svc.enrol_employee(emp2, emp2.employee_id, c1.course_id)
    enr3 = enr_svc.enrol_employee(manager, manager.employee_id, c1.course_id)

    assert enr2.status == STATUS_WAITLISTED
    assert enr3.status == STATUS_WAITLISTED

    # Cannot complete a WAITLISTED enrolment
    with pytest.raises(BusinessRuleException):
        enr_svc.complete_course(admin, enr2.enrolment_id)

    # Cannot manually promote when course is full
    with pytest.raises(CourseFullException):
        enr_svc.promote_waitlisted_employee(admin, c1.course_id)

    # Dropping enrolled emp1 frees 1 seat and FIFO-promotes emp2 (not manager)
    drop_result = enr_svc.drop_enrolment(emp1, enr1.enrolment_id)
    assert drop_result["dropped"].status == STATUS_DROPPED
    assert drop_result["promoted"] is not None
    assert drop_result["promoted"].enrolment_id == enr2.enrolment_id
    assert drop_result["promoted"].status == STATUS_ENROLLED
