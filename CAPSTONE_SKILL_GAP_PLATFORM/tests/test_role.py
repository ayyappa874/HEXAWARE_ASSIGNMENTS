"""Role and Skill unit tests covering TC03, TC04, TC16, and duplicate mappings."""

import pytest

from entity.role_skill_requirement import RoleSkillRequirement
from exception import (
    BusinessRuleException,
    InvalidSkillLevelException,
    NotFoundException,
    ValidationException,
)


@pytest.mark.parametrize("valid_level", [1, 2, 3, 4, 5])
def test_tc03_valid_skill_levels_accepted(platform_env, valid_level: int) -> None:
    """TC03: Skill levels 1 through 5 pass BR4 validation."""
    req = RoleSkillRequirement(role_id=1, skill_id=1, required_level=valid_level)
    assert req.required_level == valid_level


@pytest.mark.parametrize("bad_level", [0, -1, 6, 10, True, "3"])
def test_tc04_skill_level_outside_1_to_5_rejected(bad_level) -> None:
    """TC04 & TC17: Skill levels outside 1–5 raise InvalidSkillLevelException (ValidationException)."""
    with pytest.raises(InvalidSkillLevelException):
        RoleSkillRequirement(role_id=1, skill_id=1, required_level=bad_level)  # type: ignore[arg-type]


def test_role_and_skill_creation_and_duplicate_mapping_prevention(platform_env) -> None:
    """FR1: Duplicate role-skill mappings are rejected and missing IDs raise NotFoundException."""
    admin = platform_env["admin"]
    role_svc = platform_env["services"]["role"]
    skill_svc = platform_env["services"]["skill"]

    new_role = role_svc.create_role(admin, "Cloud Architect", "Designs cloud platforms")
    new_skill = skill_svc.create_skill(admin, "Docker", "DevOps", "Container packaging")

    assert new_role.role_id is not None and new_skill.skill_id is not None
    role_svc.add_role_skill_requirement(admin, new_role.role_id, new_skill.skill_id, 4)

    with pytest.raises(BusinessRuleException):
        role_svc.add_role_skill_requirement(admin, new_role.role_id, new_skill.skill_id, 5)

    with pytest.raises(NotFoundException):
        role_svc.get_role(99999)

    with pytest.raises(ValidationException):
        role_svc.create_role(admin, "   ")
