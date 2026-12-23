"""Application entry point wiring dependencies and starting the console UI."""

from dao import CourseDAO, EmployeeDAO, EnrolmentDAO, RoleDAO, SkillDAO
from exception import SkillGapPlatformError
from logging_service import ActivityLogService, ActivityLogger
from main import ApplicationContext, SkillGapCLIApp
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
from util.db_connection import SQLServerConnectionManager
from util.mongo_connection import MongoConnectionManager


def build_application_context(use_test_db: bool = False) -> ApplicationContext:
    """Compose DAOs, MongoDB audit logger, and services via dependency injection."""
    config = DatabaseConfig.from_env(use_test_db=use_test_db)
    sql_manager = SQLServerConnectionManager(config)
    mongo_manager = MongoConnectionManager(config)

    # Ensure MongoDB indexes are ready before starting workflows
    mongo_manager.ensure_indexes()

    employee_dao = EmployeeDAO(sql_manager)
    role_dao = RoleDAO(sql_manager)
    skill_dao = SkillDAO(sql_manager)
    course_dao = CourseDAO(sql_manager)
    enrolment_dao = EnrolmentDAO(sql_manager)

    activity_logger = ActivityLogger(mongo_manager=mongo_manager)
    activity_log_service = ActivityLogService(activity_logger)

    employee_service = EmployeeService(
        employee_dao=employee_dao,
        role_dao=role_dao,
        skill_dao=skill_dao,
        activity_log_service=activity_log_service,
        db_manager=sql_manager,
    )
    role_service = RoleService(
        role_dao=role_dao,
        skill_dao=skill_dao,
        activity_log_service=activity_log_service,
    )
    skill_service = SkillService(
        skill_dao=skill_dao,
        activity_log_service=activity_log_service,
    )
    skill_gap_service = SkillGapService(
        employee_dao=employee_dao,
        role_dao=role_dao,
        course_dao=course_dao,
        activity_log_service=activity_log_service,
    )
    course_service = CourseService(
        course_dao=course_dao,
        skill_dao=skill_dao,
        enrolment_dao=enrolment_dao,
        activity_log_service=activity_log_service,
    )
    enrolment_service = EnrolmentService(
        db_manager=sql_manager,
        enrolment_dao=enrolment_dao,
        course_dao=course_dao,
        employee_dao=employee_dao,
        activity_log_service=activity_log_service,
    )
    report_service = ReportService(
        employee_dao=employee_dao,
        role_dao=role_dao,
        course_dao=course_dao,
        skill_gap_service=skill_gap_service,
    )

    return ApplicationContext(
        employee_service=employee_service,
        role_service=role_service,
        skill_service=skill_service,
        skill_gap_service=skill_gap_service,
        course_service=course_service,
        enrolment_service=enrolment_service,
        report_service=report_service,
        activity_log_service=activity_log_service,
    )


def main() -> None:
    """Initialize application wiring and run the interactive console loop."""
    try:
        context = build_application_context()
        app = SkillGapCLIApp(context)
        app.run()
    except SkillGapPlatformError as exc:
        print(f"Startup failed: {exc}")


if __name__ == "__main__":
    main()
