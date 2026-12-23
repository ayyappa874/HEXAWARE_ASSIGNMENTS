"""Skill-gap calculation unit tests covering TC12 and negative-gap clamping."""

import pytest

from entity.employee_skill import EmployeeSkill
from exception import AuthorizationException


def test_tc12_skill_gap_calculation_and_recommendations(platform_env) -> None:
    """TC12: Computes positive-only gaps, flags missing skills as 0, and recommends courses."""
    emp1 = platform_env["emp1"]  # Has Python=3, SQL=2
    backend_role = platform_env["roles"]["backend"]  # Requires Python=4, SQL=4, pytest=4
    sgs = platform_env["services"]["skill_gap"]

    report = sgs.calculate_skill_gap(emp1, emp1.employee_id, backend_role.role_id)

    assert report["total_gap_score"] == 7  # (4-3) + (4-2) + (4-0) = 1 + 2 + 4
    assert report["missing_skills"] == ["Unit Testing with pytest"]
    recommended_codes = {c["course_code"] for c in report["recommended_courses"]}
    assert recommended_codes == {"CRS-101", "CRS-102"}


def test_negative_skill_gap_not_subtracted_from_total(platform_env) -> None:
    """FR3: Exceeding a role requirement produces gap 0, never negative."""
    emp1 = platform_env["emp1"]
    junior_role = platform_env["roles"]["junior"]  # Python=3, SQL=2
    python_skill = platform_env["skills"]["python"]
    platform_env["daos"]["employee"].upsert_employee_skill(
        EmployeeSkill(emp1.employee_id, python_skill.skill_id, 5)  # Exceeds req 3 by 2
    )
    sgs = platform_env["services"]["skill_gap"]

    report = sgs.calculate_skill_gap(emp1, emp1.employee_id, junior_role.role_id)
    python_row = next(s for s in report["skills"] if s["skill_name"] == "Python Programming")
    assert python_row["gap"] == 0
    assert report["total_gap_score"] == 0


def test_skill_gap_rbac_prevents_viewing_other_employees(platform_env) -> None:
    """RBAC: An employee cannot run skill-gap analysis for a peer."""
    emp1 = platform_env["emp1"]
    emp2 = platform_env["emp2"]
    sgs = platform_env["services"]["skill_gap"]

    with pytest.raises(AuthorizationException):
        sgs.calculate_skill_gap(emp1, emp2.employee_id)
