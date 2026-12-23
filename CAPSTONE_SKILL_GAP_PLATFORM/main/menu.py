"""Shared CLI context, input validation helpers, and Reports / Activity Log menus."""

from dataclasses import dataclass
from datetime import datetime, timezone
from getpass import getpass
import sys
from typing import Callable, Optional

from entity.employee import Employee
from exception import (
    AuthorizationException,
    BusinessRuleException,
    CourseFullException,
    DuplicateEnrolmentException,
    InvalidSkillLevelException,
    NotFoundException,
    SkillGapPlatformError,
    ValidationException,
)
from logging_service.activity_log_service import ActivityLogService
from reports.report_formatter import (
    format_activity_logs,
    format_operation_counts,
    format_r1_report,
    format_r2_report,
    format_r3_report,
    format_table,
)
from service.interfaces.service_interfaces import (
    ICourseService,
    IEmployeeService,
    IEnrolmentService,
    IReportService,
    IRoleService,
    ISkillGapService,
    ISkillService,
)


@dataclass
class ApplicationContext:
    """Holds injected service instances and the active authenticated user."""

    employee_service: IEmployeeService
    role_service: IRoleService
    skill_service: ISkillService
    skill_gap_service: ISkillGapService
    course_service: ICourseService
    enrolment_service: IEnrolmentService
    report_service: IReportService
    activity_log_service: ActivityLogService
    current_user: Optional[Employee] = None


def print_header(title: str) -> None:
    """Print a clean section banner."""
    print(f"\n--- {title} ---")


def prompt_non_empty(label: str) -> str:
    """Prompt until a non-blank string is entered."""
    while True:
        value = input(f"{label}: ").strip()
        if value:
            return value
        print("Input cannot be empty. Please try again.")


def prompt_optional(label: str) -> Optional[str]:
    """Prompt for an optional string (Enter skips -> None)."""
    value = input(f"{label} (press Enter to skip): ").strip()
    return value if value else None


def prompt_int(label: str) -> int:
    """Prompt until a valid integer is entered."""
    while True:
        raw = input(f"{label}: ").strip()
        try:
            return int(raw)
        except ValueError:
            print("Invalid number. Please enter a valid integer.")


def prompt_optional_int(label: str) -> Optional[int]:
    """Prompt for an optional integer (Enter skips -> None)."""
    while True:
        raw = input(f"{label} (press Enter to skip): ").strip()
        if not raw:
            return None
        try:
            return int(raw)
        except ValueError:
            print("Invalid number. Please enter a valid integer or press Enter to skip.")


def prompt_utc_datetime(label: str) -> datetime:
    """Prompt for a date/time in YYYY-MM-DD or YYYY-MM-DD HH:MM format (UTC)."""
    formats = ("%Y-%m-%d %H:%M", "%Y-%m-%d")
    while True:
        raw = input(f"{label} (YYYY-MM-DD or YYYY-MM-DD HH:MM UTC): ").strip()
        for fmt in formats:
            try:
                parsed = datetime.strptime(raw, fmt)
                return parsed.replace(tzinfo=timezone.utc)
            except ValueError:
                continue
        print("Invalid date format. Use e.g. 2026-12-16 or 2026-12-16 14:30.")


def run_safe_action(action: Callable[[], None]) -> None:
    """Execute a menu action and display friendly messages for domain exceptions."""
    try:
        action()
    except InvalidSkillLevelException as exc:
        print(f"\n[Skill Level Error] {exc.message}")
    except DuplicateEnrolmentException as exc:
        print(f"\n[Duplicate Enrolment] {exc.message}")
    except CourseFullException as exc:
        print(f"\n[Course Full] {exc.message}")
    except AuthorizationException as exc:
        print(f"\n[Access Denied] {exc.message}")
    except NotFoundException as exc:
        print(f"\n[Not Found] {exc.message}")
    except ValidationException as exc:
        print(f"\n[Validation Error] {exc.message}")
    except BusinessRuleException as exc:
        print(f"\n[Business Rule Error] {exc.message}")
    except SkillGapPlatformError as exc:
        print(f"\n[Platform Error] {exc.message}")


class ReportsMenu:
    """Sub-menu for mandatory reports R1, R2, and R3."""

    def __init__(self, ctx: ApplicationContext) -> None:
        self._ctx = ctx

    def show(self) -> None:
        while True:
            print_header("REPORTS")
            print("1. R1 - Skill Gap per Employee")
            print("2. R2 - Course Completion Rate")
            print("3. R3 - Most Required Skills Across Roles")
            print("4. Back")

            choice = input("Select an option (1-4): ").strip()
            if choice == "1":
                run_safe_action(self._show_r1)
            elif choice == "2":
                run_safe_action(self._show_r2)
            elif choice == "3":
                run_safe_action(self._show_r3)
            elif choice == "4":
                return
            else:
                print("Invalid choice. Please enter a number from 1 to 4.")

    def _show_r1(self) -> None:
        assert self._ctx.current_user is not None
        emp_id = prompt_optional_int("Filter by Employee ID")
        rows = self._ctx.report_service.generate_r1_skill_gap_report(
            self._ctx.current_user, employee_id=emp_id
        )
        print("\nR1 - Skill Gap per Employee:")
        print(format_r1_report(rows))

    def _show_r2(self) -> None:
        assert self._ctx.current_user is not None
        rows = self._ctx.report_service.generate_r2_course_completion_report(
            self._ctx.current_user
        )
        print("\nR2 - Course Completion Rate:")
        print(format_r2_report(rows))

    def _show_r3(self) -> None:
        assert self._ctx.current_user is not None
        rows = self._ctx.report_service.generate_r3_most_required_skills_report(
            self._ctx.current_user
        )
        print("\nR3 - Most Required Skills Across Roles:")
        print(format_r3_report(rows))


class ActivityLogMenu:
    """Sub-menu for inspecting MongoDB audit logs."""

    def __init__(self, ctx: ApplicationContext) -> None:
        self._ctx = ctx

    def show(self) -> None:
        while True:
            print_header("MONGODB ACTIVITY LOGS")
            print("1. View Recent Activity")
            print("2. Search by Record ID")
            print("3. Search by Date Range")
            print("4. Filter by Operation")
            print("5. Count Operations")
            print("6. Back")

            choice = input("Select an option (1-6): ").strip()
            if choice == "1":
                run_safe_action(self._view_recent)
            elif choice == "2":
                run_safe_action(self._search_record)
            elif choice == "3":
                run_safe_action(self._search_dates)
            elif choice == "4":
                run_safe_action(self._filter_operation)
            elif choice == "5":
                run_safe_action(self._count_operations)
            elif choice == "6":
                return
            else:
                print("Invalid choice. Please enter a number from 1 to 6.")

    def _view_recent(self) -> None:
        assert self._ctx.current_user is not None
        limit = prompt_optional_int("Max records (default 20)") or 20
        docs = self._ctx.activity_log_service.get_recent_activity(
            self._ctx.current_user, limit=limit
        )
        print(format_activity_logs(docs))

    def _search_record(self) -> None:
        assert self._ctx.current_user is not None
        rec_id = prompt_non_empty("Enter Record ID (e.g., ENR-1, EMP-104)")
        docs = self._ctx.activity_log_service.search_by_record_id(
            self._ctx.current_user, rec_id
        )
        print(format_activity_logs(docs))

    def _search_dates(self) -> None:
        assert self._ctx.current_user is not None
        start_dt = prompt_utc_datetime("Start")
        end_dt = prompt_utc_datetime("End")
        docs = self._ctx.activity_log_service.search_by_date_range(
            self._ctx.current_user, start_dt, end_dt
        )
        print(format_activity_logs(docs))

    def _filter_operation(self) -> None:
        assert self._ctx.current_user is not None
        op_name = prompt_optional("Operation Name (e.g., COURSE_ENROLLED)")
        actor = prompt_optional("Performed By Employee Code (e.g., EMP-101)")
        docs = self._ctx.activity_log_service.filter_by_operation(
            self._ctx.current_user, operation_name=op_name, performed_by=actor
        )
        print(format_activity_logs(docs))

    def _count_operations(self) -> None:
        assert self._ctx.current_user is not None
        counts = self._ctx.activity_log_service.get_operation_counts(
            self._ctx.current_user
        )
        print("\nActivity Log Counts (MongoDB Aggregation):")
        print(format_operation_counts(counts))


def _collect_employee_fields(ctx: ApplicationContext) -> tuple:
    """Collect validated employee creation inputs after displaying available roles."""
    roles = ctx.role_service.list_roles()
    print("\nAvailable Roles:")
    print(format_table(["Role ID", "Role Name"], [[r.role_id, r.role_name] for r in roles]))

    code = prompt_non_empty("Employee Code (e.g., EMP-108)")
    name = prompt_non_empty("Full Name")
    email = prompt_non_empty("Email")
    pwd = (
        getpass("Initial Password (min 6 chars): ")
        if sys.stdin.isatty()
        else input("Initial Password (min 6 chars): ")
    )
    role_id = prompt_int("Assigned Role ID")
    mgr_id = prompt_optional_int("Manager Employee ID")
    return code, name, email, pwd, role_id, mgr_id


def prompt_and_register_employee(ctx: ApplicationContext) -> None:
    """Direct employee registration by L&D Admin (RBAC enforced)."""
    assert ctx.current_user is not None
    code, name, email, pwd, role_id, mgr_id = _collect_employee_fields(ctx)
    user_role = (
        prompt_optional("User Role (EMPLOYEE/MANAGER/LD_ADMIN, default EMPLOYEE)")
        or "EMPLOYEE"
    )
    created = ctx.employee_service.register_employee(
        ctx.current_user,
        code,
        name,
        email,
        pwd,
        role_id,
        user_role=user_role,
        manager_id=mgr_id,
    )
    print(f"Created employee: {created}")


def prompt_and_submit_employee_request(ctx: ApplicationContext) -> None:
    """Submit a new employee account request pending L&D Admin approval."""
    code, name, email, pwd, role_id, mgr_id = _collect_employee_fields(ctx)
    requester = ctx.current_user.employee_code if ctx.current_user else "SELF"
    req = ctx.employee_service.submit_employee_request(
        employee_code=code,
        full_name=name,
        email=email,
        plain_password=pwd,
        role_id=role_id,
        manager_id=mgr_id,
        requested_by=requester,
    )
    print(
        f"\nRequest #{req['request_id']} submitted for {req['employee_code']} ({req['full_name']})! "
        "Status: PENDING L&D Admin approval before the employee is added to the database."
    )
