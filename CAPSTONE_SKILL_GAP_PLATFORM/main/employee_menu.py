"""Employee Portal console menu."""

from main.menu import (
    ApplicationContext,
    print_header,
    prompt_and_submit_employee_request,
    prompt_int,
    prompt_optional_int,
    run_safe_action,
)
from reports.report_formatter import format_skill_gap_detail, format_table
from util.constants import STATUS_COMPLETED


class EmployeePortalMenu:
    """Menu workflows for the Employee Portal."""

    def __init__(self, ctx: ApplicationContext) -> None:
        self._ctx = ctx

    def show(self) -> None:
        while True:
            print_header("EMPLOYEE PORTAL")
            print("1. View My Profile")
            print("2. View My Skills")
            print("3. View My Skill Gap")
            print("4. View Recommended Courses")
            print("5. Enrol in Course")
            print("6. View My Enrolments")
            print("7. Create New Employee (Requires Admin Approval)")
            print("8. Back")

            choice = input("Select an option (1-8): ").strip()
            if choice == "1":
                run_safe_action(self._view_profile)
            elif choice == "2":
                run_safe_action(self._view_skills)
            elif choice == "3":
                run_safe_action(self._view_skill_gap)
            elif choice == "4":
                run_safe_action(self._view_recommended_courses)
            elif choice == "5":
                run_safe_action(self._enrol_in_course)
            elif choice == "6":
                run_safe_action(self._view_enrolments)
            elif choice == "7":
                run_safe_action(lambda: prompt_and_submit_employee_request(self._ctx))
            elif choice == "8":
                return
            else:
                print("Invalid choice. Please enter a number from 1 to 8.")

    def _view_profile(self) -> None:
        user = self._ctx.current_user
        assert user is not None and user.employee_id is not None
        profile = self._ctx.employee_service.get_employee_details(user, user.employee_id)
        print(
            format_table(
                ["ID", "Code", "Name", "Email", "Access Role", "Job Role", "Manager"],
                [[
                    profile["employee_id"],
                    profile["employee_code"],
                    profile["full_name"],
                    profile["email"],
                    profile["user_role"],
                    profile["role_name"],
                    profile["manager_name"] or "None",
                ]],
            )
        )

    def _view_skills(self) -> None:
        user = self._ctx.current_user
        assert user is not None and user.employee_id is not None
        skills = self._ctx.employee_service.get_employee_skills(user, user.employee_id)
        print(
            format_table(
                ["Skill ID", "Skill Name", "Category", "Current Level (1-5)"],
                [
                    [s["skill_id"], s["skill_name"], s["category"], s["current_level"]]
                    for s in skills
                ],
            )
        )

    def _view_skill_gap(self) -> None:
        user = self._ctx.current_user
        assert user is not None and user.employee_id is not None
        print("\nAvailable Roles:")
        roles = self._ctx.role_service.list_roles()
        print(format_table(["Role ID", "Role Name"], [[r.role_id, r.role_name] for r in roles]))
        target_role_id = prompt_optional_int("Target Role ID (Enter for current role)")
        report = self._ctx.skill_gap_service.calculate_skill_gap(
            user, user.employee_id, target_role_id=target_role_id
        )
        print("\n" + format_skill_gap_detail(report))

    def _view_recommended_courses(self) -> None:
        user = self._ctx.current_user
        assert user is not None and user.employee_id is not None
        target_role_id = prompt_optional_int("Target Role ID (Enter for current role)")
        report = self._ctx.skill_gap_service.calculate_skill_gap(
            user, user.employee_id, target_role_id=target_role_id
        )
        print(f"\nRecommended Courses for Target Role '{report['target_role']}':")
        print(
            format_table(
                ["Course ID", "Code", "Title", "Skill Covered", "Capacity", "Available Seats"],
                [
                    [
                        c["course_id"],
                        c["course_code"],
                        c["title"],
                        c["skill_name"],
                        c["capacity"],
                        c["available_seats"],
                    ]
                    for c in report["recommended_courses"]
                ],
            )
        )

    def _enrol_in_course(self) -> None:
        user = self._ctx.current_user
        assert user is not None and user.employee_id is not None
        courses = self._ctx.course_service.list_courses(active_only=True)
        print("\nActive Courses:")
        print(
            format_table(
                ["Course ID", "Code", "Title", "Capacity"],
                [[c.course_id, c.course_code, c.title, c.capacity] for c in courses],
            )
        )
        course_id = prompt_int("Enter Course ID to enrol")
        enrolment = self._ctx.enrolment_service.enrol_employee(
            user, user.employee_id, course_id
        )
        print(
            f"\nSuccess! Enrolment #{enrolment.enrolment_id} created with status: "
            f"{enrolment.status}"
        )

    def _view_enrolments(self) -> None:
        user = self._ctx.current_user
        assert user is not None and user.employee_id is not None
        enrolments = self._ctx.enrolment_service.get_employee_enrolments(
            user, user.employee_id
        )
        print("\nAll My Enrolments:")
        print(
            format_table(
                ["Enrolment ID", "Course Code", "Title", "Status", "Enrolled At", "Completed At"],
                [
                    [
                        e["enrolment_id"],
                        e["course_code"],
                        e["course_title"],
                        e["status"],
                        str(e["enrolled_at"])[:19] if e["enrolled_at"] else "-",
                        str(e["completed_at"])[:19] if e["completed_at"] else "-",
                    ]
                    for e in enrolments
                ],
            )
        )
        completed = [e for e in enrolments if e["status"] == STATUS_COMPLETED]
        print(f"Completed Courses Count: {len(completed)}")
