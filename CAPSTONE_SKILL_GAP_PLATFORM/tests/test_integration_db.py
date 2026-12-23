"""End-to-end integration tests against isolated SkillGapDB_Test and SkillGapAuditDB_Test."""

from typing import Generator

import pytest

from dao import CourseDAO, EmployeeDAO, EnrolmentDAO, RoleDAO, SkillDAO
from entity import Course, CourseSkill, Employee, Role, RoleSkillRequirement, Skill
from exception import BusinessRuleException, DuplicateEnrolmentException
from logging_service import ActivityLogService, ActivityLogger
from service import (
    CourseService,
    EmployeeService,
    EnrolmentService,
    ReportService,
    RoleService,
    SkillGapService,
    SkillService,
)
from util.config import DatabaseConfig
from util.constants import (
    ROLE_EMPLOYEE,
    ROLE_LD_ADMIN,
    STATUS_COMPLETED,
    STATUS_DROPPED,
    STATUS_ENROLLED,
    STATUS_WAITLISTED,
)
from util.db_connection import SQLServerConnectionManager
from util.mongo_connection import MongoConnectionManager
from util.security import hash_password


@pytest.fixture
def isolated_integration_env() -> Generator[dict, None, None]:
    """Reset SkillGapDB_Test and SkillGapAuditDB_Test cleanly for each integration test."""
    config = DatabaseConfig.from_env(use_test_db=True)
    assert config.sql_database == "SkillGapDB_Test", "Refusing to wipe non-test SQL DB!"
    assert config.mongo_database == "SkillGapAuditDB_Test", "Refusing to wipe non-test Mongo DB!"

    sql_mgr = SQLServerConnectionManager(config)
    mongo_mgr = MongoConnectionManager(config)
    mongo_mgr.get_collection().drop()
    mongo_mgr.ensure_indexes()

    with sql_mgr.transaction() as (_, cur):
        for tbl in (
            "dbo.PendingEmployee",
            "dbo.Enrolment",
            "dbo.CourseSkill",
            "dbo.Course",
            "dbo.EmployeeSkill",
            "dbo.RoleSkillRequirement",
            "dbo.Employee",
            "dbo.Skill",
            "dbo.Role",
        ):
            cur.execute(f"DELETE FROM {tbl};")

    ed = EmployeeDAO(sql_mgr)
    rd = RoleDAO(sql_mgr)
    sd = SkillDAO(sql_mgr)
    cd = CourseDAO(sql_mgr)
    end = EnrolmentDAO(sql_mgr)

    logger = ActivityLogger(mongo_manager=mongo_mgr)
    audit = ActivityLogService(logger)

    es = EmployeeService(ed, rd, sd, audit, sql_mgr)
    rs = RoleService(rd, sd, audit)
    ss = SkillService(sd, audit)
    sgs = SkillGapService(ed, rd, cd, audit)
    cs = CourseService(cd, sd, end, audit)
    ens = EnrolmentService(sql_mgr, end, cd, ed, audit)
    reps = ReportService(ed, rd, cd, sgs)

    role_admin = rd.create(Role("L&D Admin"))
    role_dev = rd.create(Role("Python Developer"))
    skill_py = sd.create(Skill("Python", "Programming"))
    assert role_dev.role_id and role_admin.role_id and skill_py.skill_id
    rd.add_skill_requirement(RoleSkillRequirement(role_dev.role_id, skill_py.skill_id, 3))

    pw_hash = hash_password("Test@123")
    admin = ed.create(
        Employee("T-ADMIN", "Test Admin", "tadmin@test.local", pw_hash, role_admin.role_id, ROLE_LD_ADMIN)
    )
    learner1 = ed.create(
        Employee("T-EMP1", "Learner One", "l1@test.local", pw_hash, role_dev.role_id, ROLE_EMPLOYEE)
    )
    learner2 = ed.create(
        Employee("T-EMP2", "Learner Two", "l2@test.local", pw_hash, role_dev.role_id, ROLE_EMPLOYEE)
    )

    course = cs.create_course(admin, "T-CRS-1", "Test Python Course", capacity=1)
    assert course.course_id is not None
    cs.map_course_skill(admin, course.course_id, skill_py.skill_id)

    try:
        yield {
            "sql": sql_mgr,
            "mongo": mongo_mgr,
            "admin": admin,
            "l1": learner1,
            "l2": learner2,
            "course": course,
            "skill": skill_py,
            "services": {
                "employee": es,
                "role": rs,
                "skill": ss,
                "skill_gap": sgs,
                "course": cs,
                "enrolment": ens,
                "report": reps,
                "audit": audit,
            },
            "daos": {"employee": ed},
        }
    finally:
        mongo_mgr.get_collection().drop()
        mongo_mgr.close()


def test_integration_sql_transactions_waitlist_completion_and_mongo_audit(
    isolated_integration_env,
) -> None:
    """Verify real SQL Server constraints, FIFO promotion, atomic completion, and MongoDB logs."""
    env = isolated_integration_env
    admin = env["admin"]
    l1 = env["l1"]
    l2 = env["l2"]
    course = env["course"]
    skill = env["skill"]
    ens = env["services"]["enrolment"]
    audit = env["services"]["audit"]

    # 1. l1 gets seat (ENROLLED), l2 gets WAITLISTED (BR1)
    enr1 = ens.enrol_employee(l1, l1.employee_id, course.course_id)
    enr2 = ens.enrol_employee(l2, l2.employee_id, course.course_id)
    assert enr1.status == STATUS_ENROLLED
    assert enr2.status == STATUS_WAITLISTED

    # 2. Duplicate enrolment rejected (BR2)
    with pytest.raises(DuplicateEnrolmentException):
        ens.enrol_employee(l1, l1.employee_id, course.course_id)

    # 3. l1 drops -> l2 auto-promoted FIFO to ENROLLED
    drop_res = ens.drop_enrolment(l1, enr1.enrolment_id)
    assert drop_res["dropped"].status == STATUS_DROPPED
    assert drop_res["promoted"].enrolment_id == enr2.enrolment_id
    assert drop_res["promoted"].status == STATUS_ENROLLED

    # 4. Complete l2 -> Skill Python increases 0 -> 1 in SQL Server
    comp_res = ens.complete_course(admin, enr2.enrolment_id)
    assert comp_res["enrolment"].status == STATUS_COMPLETED
    l2_skill = env["daos"]["employee"].get_employee_skill(l2.employee_id, skill.skill_id)
    assert l2_skill is not None and l2_skill.current_level == 1

    # 5. Verify MongoDB audit logs & aggregation pipeline against real MongoDB
    counts = audit.get_operation_counts(admin)
    count_map = {row["operation_name"]: row["count"] for row in counts}
    assert count_map["COURSE_ENROLLED"] == 1
    assert count_map["COURSE_WAITLISTED"] == 1
    assert count_map["ENROLMENT_DROPPED"] == 1
    assert count_map["WAITLIST_PROMOTED"] == 1
    assert count_map["COURSE_COMPLETED"] == 1
    assert count_map["SKILL_LEVEL_INCREASED"] == 1


def test_integration_sql_transaction_rollback_preserves_consistency(
    isolated_integration_env,
) -> None:
    """Verify SQLServerConnectionManager.transaction rolls back both tables on failure."""
    env = isolated_integration_env
    sql_mgr = env["sql"]
    l1 = env["l1"]
    course = env["course"]
    skill = env["skill"]
    ens = env["services"]["enrolment"]

    enr1 = ens.enrol_employee(l1, l1.employee_id, course.course_id)
    assert enr1.status == STATUS_ENROLLED

    with pytest.raises(Exception):
        with sql_mgr.transaction() as (_, cur):
            cur.execute(
                "UPDATE dbo.Enrolment SET Status = N'COMPLETED', CompletedAt = SYSUTCDATETIME() WHERE EnrolmentId = ?;",
                (enr1.enrolment_id,),
            )
            # Violate CK_Test_ES_Level (1..5) to force rollback
            cur.execute(
                "INSERT INTO dbo.EmployeeSkill (EmployeeId, SkillId, CurrentLevel) VALUES (?, ?, 9);",
                (l1.employee_id, skill.skill_id),
            )

    # Confirm Enrolment stayed ENROLLED (not partially committed)
    reloaded = env["services"]["enrolment"].get_employee_enrolments(l1, l1.employee_id)
    assert reloaded[0]["status"] == STATUS_ENROLLED


def test_integration_pending_employee_approval_workflow(
    isolated_integration_env,
) -> None:
    """Verify PendingEmployee stays staged in SQL Server until L&D Admin approves."""
    env = isolated_integration_env
    admin = env["admin"]
    es = env["services"]["employee"]
    ed = env["daos"]["employee"]

    req = es.submit_employee_request(
        employee_code="T-PEND1",
        full_name="Pending Integration User",
        email="pend.int@test.local",
        plain_password="Password@1",
        role_id=env["l1"].role_id,
        requested_by="SELF",
    )
    assert req["status"] == "PENDING"
    assert ed.get_by_code("T-PEND1") is None

    approved = es.approve_employee_request(admin, req["request_id"])
    assert approved.employee_code == "T-PEND1"
    assert ed.get_by_code("T-PEND1") is not None
    assert len(es.list_pending_employee_requests(admin)) == 0
    assert es.authenticate("pend.int@test.local", "Password@1").employee_code == "T-PEND1"
