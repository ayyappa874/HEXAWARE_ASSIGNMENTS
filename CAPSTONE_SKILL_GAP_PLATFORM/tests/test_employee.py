"""Employee unit tests covering TC01, TC02, TC16, and TC17."""

import pytest

from entity.employee import Employee
from exception import AuthorizationException, NotFoundException, ValidationException


def test_tc01_successful_employee_creation(platform_env) -> None:
    """TC01: L&D Admin registers a valid new employee."""
    admin = platform_env["admin"]
    junior_role = platform_env["roles"]["junior"]
    emp_service = platform_env["services"]["employee"]

    created = emp_service.register_employee(
        actor=admin,
        employee_code="EMP-201",
        full_name="Karthik Rao",
        email="karthik.rao@test.local",
        plain_password="Password@1",
        role_id=junior_role.role_id,
        manager_id=platform_env["manager"].employee_id,
    )

    assert created.employee_id is not None
    assert created.employee_code == "EMP-201"
    assert created.email == "karthik.rao@test.local"
    assert created.password_hash.startswith("pbkdf2_sha256$")


def test_tc02_invalid_employee_input_raises_validation_exception(platform_env) -> None:
    """TC02 & TC17: Blank name or malformed email raises ValidationException."""
    admin = platform_env["admin"]
    junior_role = platform_env["roles"]["junior"]
    emp_service = platform_env["services"]["employee"]

    with pytest.raises(ValidationException):
        Employee(
            employee_code="EMP-202",
            full_name="   ",
            email="valid@test.local",
            password_hash="hash",
            role_id=junior_role.role_id,
        )

    with pytest.raises(ValidationException):
        emp_service.register_employee(
            actor=admin,
            employee_code="EMP-202",
            full_name="Valid Name",
            email="not-an-email",
            plain_password="Password@1",
            role_id=junior_role.role_id,
        )


def test_tc16_nonexistent_employee_raises_not_found(platform_env) -> None:
    """TC16: Looking up a nonexistent employee ID raises NotFoundException."""
    admin = platform_env["admin"]
    emp_service = platform_env["services"]["employee"]

    with pytest.raises(NotFoundException):
        emp_service.get_employee_details(admin, 99999)


def test_employee_rbac_blocks_cross_employee_access(platform_env) -> None:
    """RBAC: Standard employees cannot view another employee's profile."""
    emp1 = platform_env["emp1"]
    emp2 = platform_env["emp2"]
    emp_service = platform_env["services"]["employee"]

    with pytest.raises(AuthorizationException):
        emp_service.get_employee_details(emp1, emp2.employee_id)


def test_pending_employee_requires_admin_approval_before_db_insert(platform_env) -> None:
    """Pending registration is NOT added to Employee until L&D Admin approves."""
    admin = platform_env["admin"]
    emp1 = platform_env["emp1"]
    junior_role = platform_env["roles"]["junior"]
    emp_service = platform_env["services"]["employee"]

    req = emp_service.submit_employee_request(
        employee_code="EMP-301",
        full_name="Pending Learner",
        email="pending.learner@test.local",
        plain_password="Password@1",
        role_id=junior_role.role_id,
        requested_by="SELF",
    )
    assert req["status"] == "PENDING"
    assert platform_env["daos"]["employee"].get_by_code("EMP-301") is None

    # Non-admin cannot approve
    with pytest.raises(AuthorizationException):
        emp_service.approve_employee_request(emp1, req["request_id"])

    # Cannot authenticate before approval
    with pytest.raises(AuthorizationException):
        emp_service.authenticate("pending.learner@test.local", "Password@1")

    # Admin approves -> employee is created and can log in
    created = emp_service.approve_employee_request(admin, req["request_id"])
    assert created.employee_code == "EMP-301"
    logged_in = emp_service.authenticate("pending.learner@test.local", "Password@1")
    assert logged_in.employee_id == created.employee_id


def test_rejected_employee_request_not_added_to_employee_table(platform_env) -> None:
    """Rejecting a pending employee request keeps them out of Employee table."""
    admin = platform_env["admin"]
    junior_role = platform_env["roles"]["junior"]
    emp_service = platform_env["services"]["employee"]

    req = emp_service.submit_employee_request(
        employee_code="EMP-302",
        full_name="Rejected Applicant",
        email="rejected@test.local",
        plain_password="Password@1",
        role_id=junior_role.role_id,
        requested_by="EMP-104",
    )
    rejected = emp_service.reject_employee_request(admin, req["request_id"])
    assert rejected["status"] == "REJECTED"
    assert platform_env["daos"]["employee"].get_by_code("EMP-302") is None
