"""Course management unit tests covering FR4, capacity validation, and duplicate mapping."""

import pytest

from exception import BusinessRuleException, NotFoundException, ValidationException


def test_course_creation_and_skill_mapping(platform_env) -> None:
    """FR4: Create course, map skills, and prevent duplicate course-skill mappings."""
    admin = platform_env["admin"]
    course_svc = platform_env["services"]["course"]
    python_skill = platform_env["skills"]["python"]

    created = course_svc.create_course(admin, "CRS-301", "FastAPI Microservices", 5)
    assert created.course_id is not None

    course_svc.map_course_skill(admin, created.course_id, python_skill.skill_id)
    with pytest.raises(BusinessRuleException):
        course_svc.map_course_skill(admin, created.course_id, python_skill.skill_id)


def test_invalid_course_capacity_and_missing_course(platform_env) -> None:
    """TC16 & TC17: Zero capacity raises ValidationException; missing course raises NotFoundException."""
    admin = platform_env["admin"]
    course_svc = platform_env["services"]["course"]

    with pytest.raises(ValidationException):
        course_svc.create_course(admin, "CRS-302", "Bad Capacity Course", 0)

    with pytest.raises(NotFoundException):
        course_svc.get_course(88888)
