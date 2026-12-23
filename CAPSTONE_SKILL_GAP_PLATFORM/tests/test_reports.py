"""Mandatory reports unit tests covering TC13 (R1), TC14 (R2), and TC15 (R3)."""


def test_tc13_r1_skill_gap_report(platform_env) -> None:
    """TC13: R1 returns accurate individual gaps and total_gap_score per employee."""
    emp1 = platform_env["emp1"]
    report_svc = platform_env["services"]["report"]

    rows = report_svc.generate_r1_skill_gap_report(emp1)
    assert len(rows) == 2  # Junior role requires Python(3) and SQL(2)
    assert all(r["total_gap_score"] == 0 for r in rows)
    assert {r["skill_name"] for r in rows} == {"Python Programming", "SQL Server & T-SQL"}


def test_tc14_r2_course_completion_rate_report(platform_env) -> None:
    """TC14: R2 computes total, completed, active, waitlisted, and completion percentage."""
    admin = platform_env["admin"]
    emp1 = platform_env["emp1"]
    emp2 = platform_env["emp2"]
    c1 = platform_env["courses"]["c1"]  # Capacity 1
    enr_svc = platform_env["services"]["enrolment"]
    report_svc = platform_env["services"]["report"]

    enr1 = enr_svc.enrol_employee(emp1, emp1.employee_id, c1.course_id)
    enr_svc.enrol_employee(emp2, emp2.employee_id, c1.course_id)  # WAITLISTED
    enr_svc.complete_course(admin, enr1.enrolment_id)

    r2 = report_svc.generate_r2_course_completion_report(admin)
    c1_row = next(r for r in r2 if r["course_code"] == "CRS-101")
    assert c1_row["total_enrolments"] == 2
    assert c1_row["completed_enrolments"] == 1
    assert c1_row["active_enrolments"] == 0
    assert c1_row["waitlisted_enrolments"] == 1
    assert c1_row["completion_percentage"] == 50.0


def test_tc15_r3_most_required_skills_report(platform_env) -> None:
    """TC15: R3 ranks skills by number of requiring roles and average required proficiency."""
    admin = platform_env["admin"]
    report_svc = platform_env["services"]["report"]

    r3 = report_svc.generate_r3_most_required_skills_report(admin)
    # Python & SQL required by 2 roles; SQL avg=(2+4)/2=3.0, Python avg=(3+4)/2=3.5 -> Python #1
    assert r3[0]["skill_name"] == "Python Programming"
    assert r3[0]["roles_requiring_skill"] == 2
    assert r3[0]["avg_required_proficiency"] == 3.5
    assert r3[0]["skill_rank"] == 1
    assert r3[1]["skill_name"] == "SQL Server & T-SQL"
    assert r3[1]["skill_rank"] == 2
