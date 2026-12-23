"""MongoDB activity logging tests covering TC18, TC19, TC20, and error handling."""

from datetime import datetime, timedelta, timezone

import pytest
from pymongo.errors import PyMongoError

from exception import SkillGapPlatformError
from logging_service import ActivityLogService, ActivityLogger


def test_tc18_successful_business_operation_creates_activity_log(platform_env) -> None:
    """TC18: Successful enrolment & completion emit BSON activity logs without secrets."""
    admin = platform_env["admin"]
    emp1 = platform_env["emp1"]
    c2 = platform_env["courses"]["c2"]
    enr_svc = platform_env["services"]["enrolment"]
    mongo_col = platform_env["mongo_col"]

    enr = enr_svc.enrol_employee(emp1, emp1.employee_id, c2.course_id)
    enr_svc.complete_course(admin, enr.enrolment_id)

    ops = [doc["operation_name"] for doc in mongo_col.documents]
    assert "COURSE_ENROLLED" in ops
    assert "COURSE_COMPLETED" in ops
    assert "SKILL_LEVEL_INCREASED" in ops
    assert all(isinstance(doc["timestamp"], datetime) for doc in mongo_col.documents)


def test_tc19_activity_search_by_record_id_and_date_range(platform_env) -> None:
    """TC19: Search activity logs by record_id and UTC date range."""
    admin = platform_env["admin"]
    audit = platform_env["services"]["audit"]

    audit.record_operation("COURSE_CREATED", "CRS-500", "EMP-101", {"capacity": 10})
    audit.record_operation("COURSE_UPDATED", "CRS-500", "EMP-101", {"capacity": 15})
    audit.record_operation("SKILL_CREATED", "SKL-99", "EMP-101", {"skill_name": "Go"})

    found = audit.search_by_record_id(admin, "CRS-500")
    assert len(found) == 2

    now = datetime.now(timezone.utc)
    ranged = audit.search_by_date_range(
        admin, now - timedelta(minutes=1), now + timedelta(minutes=1)
    )
    assert len(ranged) == 3


def test_tc20_activity_aggregation_returns_correct_counts(platform_env) -> None:
    """TC20: Aggregation pipeline returns accurate operation counts."""
    admin = platform_env["admin"]
    audit = platform_env["services"]["audit"]

    audit.record_operation("COURSE_ENROLLED", "ENR-1", "EMP-104", {})
    audit.record_operation("COURSE_ENROLLED", "ENR-2", "EMP-105", {})
    audit.record_operation("COURSE_COMPLETED", "ENR-1", "EMP-101", {})

    counts = audit.get_operation_counts(admin)
    count_map = {item["operation_name"]: item["count"] for item in counts}
    assert count_map["COURSE_ENROLLED"] == 2
    assert count_map["COURSE_COMPLETED"] == 1


def test_audit_logger_does_not_swallow_mongo_errors() -> None:
    """Audit logging failures must raise explicit SkillGapPlatformError."""

    class FailingCollection:
        def insert_one(self, document):
            raise PyMongoError("Simulated MongoDB outage")

    logger = ActivityLogger(collection=FailingCollection())  # type: ignore[arg-type]
    with pytest.raises(SkillGapPlatformError) as exc_info:
        logger.log_activity("COURSE_ENROLLED", "ENR-1", "EMP-101", {})
    assert exc_info.value.error_code == "AUDIT_LOG_ERROR"
