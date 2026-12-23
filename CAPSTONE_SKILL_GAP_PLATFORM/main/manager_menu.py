"""Manager Portal console menu."""

from main.menu import (
    ApplicationContext,
    print_header,
    prompt_int,
    prompt_optional_int,
    run_safe_action,
)
from reports.report_formatter import format_skill_gap_detail, format_table
from util.constants import ROLE_LD_ADMIN, ROLE_MANAGER
from util.security import require_role


class ManagerPortalMenu:
    """Menu workflows for the Manager Portal."""

    def __init__(self, ctx: ApplicationContext) -> None:
        self._ctx = ctx

    def show(self) -> None:
        while True:
            print_header("MANAGER PORTAL")
            print("1. View Team Employees")
            print("2. View Employee Skill Profiles")
            print("3. Analyse Employee Skill Gaps")
            print("4. View Team Learning Progress")
            print("5. Back")

            choice = input("Select an option (1-5): ").strip()
            if choice == "1":
                run_safe_action(self._view_team_employees)
            elif choice == "2":
                run_safe_action(self._view_employee_skill_profile)
            elif choice == "3":
                run_safe_action(self._analyse_skill_gap)
            elif choice == "4":
                run_safe_action(self._view_team_progress)
            elif choice == "5":
                return
            else:
                print("Invalid choice. Please enter a number from 1 to 5.")

    def _view_team_employees(self) -> None:
        user = self._ctx.current_user
        assert user is not None
        require_role(user, [ROLE_MANAGER, ROLE_LD_ADMIN])
        employees = self._ctx.employee_service.list_accessible_employees(user)
        print(
            format_table(
                ["ID", "Code", "Full Name", "Email", "Access Role", "Job Role ID"],
                [
                    [e.employee_id, e.employee_code, e.full_name, e.email, e.user_role, e.role_id]
                    for e in employees
                ],
            )
        )

    def _view_employee_skill_profile(self) -> None:
        user = self._ctx.current_user
        assert user is not None
        require_role(user, [ROLE_MANAGER, ROLE_LD_ADMIN])
        emp_id = prompt_int("Enter Employee ID")
        details = self._ctx.employee_service.get_employee_details(user, emp_id)
        skills = self._ctx.employee_service.get_employee_skills(user, emp_id)
        print(f"\n{details['employee_code']} - {details['full_name']} ({details['role_name']})")
        print(
            format_table(
                ["Skill ID", "Skill Name", "Category", "Current Level"],
                [
                    [s["skill_id"], s["skill_name"], s["category"], s["current_level"]]
                    for s in skills
                ],
            )
        )

    def _analyse_skill_gap(self) -> None:
        user = self._ctx.current_user
        assert user is not None
        require_role(user, [ROLE_MANAGER, ROLE_LD_ADMIN])
        emp_id = prompt_int("Enter Employee ID")
        roles = self._ctx.role_service.list_roles()
        print(format_table(["Role ID", "Role Name"], [[r.role_id, r.role_name] for r in roles]))
        target_role_id = prompt_optional_int("Target Role ID (Enter for current role)")
        report = self._ctx.skill_gap_service.calculate_skill_gap(
            user, emp_id, target_role_id=target_role_id
        )
        print("\n" + format_skill_gap_detail(report))

    def _view_team_progress(self) -> None:
        user = self._ctx.current_user
        assert user is not None
        require_role(user, [ROLE_MANAGER, ROLE_LD_ADMIN])
        mgr_id = prompt_optional_int("Manager ID (Enter for yourself)")
        rows = self._ctx.enrolment_service.get_team_learning_progress(
            user, manager_id=mgr_id
        )
        print(
            format_table(
                ["Code", "Employee", "Course Code", "Course Title", "Status", "Completed At"],
                [
                    [
                        r["employee_code"],
                        r["employee_name"],
                        r["course_code"] or "-",
                        r["course_title"] or "-",
                        r["status"],
                        str(r["completed_at"])[:19] if r["completed_at"] else "-",
                    ]
                    for r in rows
                ],
            )
        )
