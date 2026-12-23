"""Course enrolment, waitlist, completion, and skill-update tests (TC05–TC09)."""

from entity.employee_skill import EmployeeSkill
from util.constants import STATUS_COMPLETED, STATUS_ENROLLED, STATUS_WAITLISTED


def test_tc05_successful_course_enrolment(platform_env) -> None:
    """TC05: Enrolling into a course with open seats yields ENROLLED status."""
    emp1 = platform_env["emp1"]
    c1 = platform_env["courses"]["c1"]  # Capacity 1
    enr_svc = platform_env["services"]["enrolment"]

    enrolment = enr_svc.enrol_employee(emp1, emp1.employee_id, c1.course_id)
    assert enrolment.status == STATUS_ENROLLED


def test_tc06_full_course_produces_waitlisted_status(platform_env) -> None:
    """TC06 (BR1): Enrolling when active seats equal capacity yields WAITLISTED status."""
    emp1 = platform_env["emp1"]
    emp2 = platform_env["emp2"]
    c1 = platform_env["courses"]["c1"]  # Capacity 1
    enr_svc = platform_env["services"]["enrolment"]

    first = enr_svc.enrol_employee(emp1, emp1.employee_id, c1.course_id)
    second = enr_svc.enrol_employee(emp2, emp2.employee_id, c1.course_id)

    assert first.status == STATUS_ENROLLED
    assert second.status == STATUS_WAITLISTED


def test_tc08_and_tc09_course_completion_upgrades_skill_and_caps_at_5(platform_env) -> None:
    """TC08 & TC09 (FR5, BR3, BR4): Completion marks COMPLETED and increases mapped skill <= 5."""
    admin = platform_env["admin"]
    emp1 = platform_env["emp1"]  # Python=3, SQL=2, no pytest
    c2 = platform_env["courses"]["c2"]  # Teaches SQL & pytest
    enr_svc = platform_env["services"]["enrolment"]
    emp_dao = platform_env["daos"]["employee"]

    enrolment = enr_svc.enrol_employee(emp1, emp1.employee_id, c2.course_id)
    result = enr_svc.complete_course(admin, enrolment.enrolment_id)

    assert result["enrolment"].status == STATUS_COMPLETED
    sql_after = emp_dao.get_employee_skill(emp1.employee_id, platform_env["skills"]["sql"].skill_id)
    pytest_after = emp_dao.get_employee_skill(emp1.employee_id, platform_env["skills"]["pytest"].skill_id)
    assert sql_after is not None and sql_after.current_level == 3  # 2 -> 3
    assert pytest_after is not None and pytest_after.current_level == 1  # 0 -> 1

    # Verify skill cap at 5 (BR4) when completing a course while already at level 5
    python_skill = platform_env["skills"]["python"]
    emp_dao.upsert_employee_skill(EmployeeSkill(emp1.employee_id, python_skill.skill_id, 5))
    c1 = platform_env["courses"]["c1"]
    enr_c1 = enr_svc.enrol_employee(emp1, emp1.employee_id, c1.course_id)
    res_c1 = enr_svc.complete_course(admin, enr_c1.enrolment_id)

    python_after = emp_dao.get_employee_skill(emp1.employee_id, python_skill.skill_id)
    assert python_after is not None and python_after.current_level == 5
    assert res_c1["skill_updates"][0]["increased"] is False
