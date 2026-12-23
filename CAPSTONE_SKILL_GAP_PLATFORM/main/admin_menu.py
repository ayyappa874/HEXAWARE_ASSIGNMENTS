"""L&D Admin Portal console menu."""

from main.menu import (
    ApplicationContext,
    print_header,
    prompt_and_register_employee,
    prompt_int,
    prompt_non_empty,
    prompt_optional,
    prompt_optional_int,
    run_safe_action,
)
from reports.report_formatter import format_table
from util.constants import ROLE_LD_ADMIN
from util.security import require_role


class AdminPortalMenu:
    """Menu workflows for the L&D Admin Portal."""

    def __init__(self, ctx: ApplicationContext) -> None:
        self._ctx = ctx

    def show(self) -> None:
        while True:
            print_header("L&D ADMIN PORTAL")
            print("1. Employee Management")
            print("2. Role Management")
            print("3. Skill Management")
            print("4. Role Skill Requirements")
            print("5. Course Management")
            print("6. Course Skill Mapping")
            print("7. Enrolment Management")
            print("8. Record Course Completion")
            print("9. View Waitlists")
            print("10. Promote Waitlisted Employee")
            print("11. Back")

            choice = input("Select an option (1-11): ").strip()
            if choice == "1":
                run_safe_action(self._employee_management)
            elif choice == "2":
                run_safe_action(self._role_management)
            elif choice == "3":
                run_safe_action(self._skill_management)
            elif choice == "4":
                run_safe_action(self._role_skill_requirements)
            elif choice == "5":
                run_safe_action(self._course_management)
            elif choice == "6":
                run_safe_action(self._course_skill_mapping)
            elif choice == "7":
                run_safe_action(self._enrolment_management)
            elif choice == "8":
                run_safe_action(self._record_completion)
            elif choice == "9":
                run_safe_action(self._view_waitlists)
            elif choice == "10":
                run_safe_action(self._promote_waitlisted)
            elif choice == "11":
                return
            else:
                print("Invalid choice. Please enter a number from 1 to 11.")

    def _require_admin(self):
        assert self._ctx.current_user is not None
        require_role(self._ctx.current_user, [ROLE_LD_ADMIN])
        return self._ctx.current_user

    def _employee_management(self) -> None:
        admin = self._require_admin()
        print(
            "\nEmployee Management: [1] List [2] Create Direct [3] Update/Assign Role "
            "[4] Add Skill [5] Update Skill [6] Pending Approvals"
        )
        sub = input("Choose (1-6): ").strip()
        if sub == "1":
            emps = self._ctx.employee_service.list_accessible_employees(admin)
            print(
                format_table(
                    ["ID", "Code", "Name", "Email", "Access Role", "Job Role ID", "Mgr ID", "Active"],
                    [
                        [e.employee_id, e.employee_code, e.full_name, e.email, e.user_role, e.role_id, e.manager_id, e.is_active]
                        for e in emps
                    ],
                )
            )
        elif sub == "2":
            prompt_and_register_employee(self._ctx)
        elif sub == "3":
            emp_id = prompt_int("Employee ID to update")
            full_name = prompt_optional("New Full Name")
            email = prompt_optional("New Email")
            role_id = prompt_optional_int("New Assigned Role ID")
            mgr_id = prompt_optional_int("New Manager ID")
            updated = self._ctx.employee_service.update_employee(
                admin, emp_id, full_name=full_name, email=email, role_id=role_id, manager_id=mgr_id
            )
            print(f"Updated employee: {updated}")
        elif sub == "4":
            emp_id = prompt_int("Employee ID")
            skill_id = prompt_int("Skill ID")
            level = prompt_int("Baseline Proficiency Level (1-5)")
            es = self._ctx.employee_service.add_employee_skill(admin, emp_id, skill_id, level)
            print(f"Added baseline skill: {es}")
        elif sub == "5":
            emp_id = prompt_int("Employee ID")
            skill_id = prompt_int("Skill ID")
            level = prompt_int("New Proficiency Level (1-5)")
            es = self._ctx.employee_service.update_employee_skill(admin, emp_id, skill_id, level)
            print(f"Updated skill: {es}")
        elif sub == "6":
            self._pending_employee_approvals(admin)
        else:
            print("Invalid sub-option.")

    def _pending_employee_approvals(self, admin) -> None:
        pending = self._ctx.employee_service.list_pending_employee_requests(admin)
        print("\nPending Employee Registration Requests:")
        print(
            format_table(
                ["Request ID", "Code", "Full Name", "Email", "Role", "Requested By", "Requested At"],
                [
                    [
                        p["request_id"],
                        p["employee_code"],
                        p["full_name"],
                        p["email"],
                        p["role_name"],
                        p["requested_by"],
                        str(p["requested_at"])[:19],
                    ]
                    for p in pending
                ],
            )
        )
        if not pending:
            return
        req_id = prompt_optional_int("Enter Request ID to review")
        if req_id is None:
            return
        decision = input("Approve or Reject? (A/R): ").strip().upper()
        if decision == "A":
            created = self._ctx.employee_service.approve_employee_request(admin, req_id)
            print(f"Approved! Added to Employee database: {created}")
        elif decision == "R":
            rejected = self._ctx.employee_service.reject_employee_request(admin, req_id)
            print(f"Rejected request #{rejected['request_id']} ({rejected['employee_code']}).")
        else:
            print("Invalid choice. Enter A to Approve or R to Reject.")

    def _role_management(self) -> None:
        admin = self._require_admin()
        print("\nRole Management: [1] List Roles [2] Create Role [3] Update Role")
        sub = input("Choose (1-3): ").strip()
        if sub == "1":
            roles = self._ctx.role_service.list_roles()
            print(format_table(["ID", "Role Name", "Description"], [[r.role_id, r.role_name, r.description] for r in roles]))
        elif sub == "2":
            name = prompt_non_empty("Role Name")
            desc = prompt_optional("Description")
            role = self._ctx.role_service.create_role(admin, name, desc)
            print(f"Created {role}")
        elif sub == "3":
            role_id = prompt_int("Role ID")
            name = prompt_optional("New Role Name")
            desc = prompt_optional("New Description")
            role = self._ctx.role_service.update_role(admin, role_id, role_name=name, description=desc)
            print(f"Updated {role}")
        else:
            print("Invalid sub-option.")

    def _skill_management(self) -> None:
        admin = self._require_admin()
        print("\nSkill Management: [1] List Skills [2] Create Skill [3] Update Skill")
        sub = input("Choose (1-3): ").strip()
        if sub == "1":
            skills = self._ctx.skill_service.list_skills()
            print(format_table(["ID", "Skill Name", "Category", "Description"], [[s.skill_id, s.skill_name, s.category, s.description] for s in skills]))
        elif sub == "2":
            name = prompt_non_empty("Skill Name")
            cat = prompt_non_empty("Category")
            desc = prompt_optional("Description")
            skill = self._ctx.skill_service.create_skill(admin, name, cat, desc)
            print(f"Created {skill}")
        elif sub == "3":
            skill_id = prompt_int("Skill ID")
            name = prompt_optional("New Skill Name")
            cat = prompt_optional("New Category")
            desc = prompt_optional("New Description")
            skill = self._ctx.skill_service.update_skill(admin, skill_id, skill_name=name, category=cat, description=desc)
            print(f"Updated {skill}")
        else:
            print("Invalid sub-option.")

    def _role_skill_requirements(self) -> None:
        admin = self._require_admin()
        print("\nRole Skill Requirements: [1] View by Role [2] Add Requirement [3] Update Level")
        sub = input("Choose (1-3): ").strip()
        if sub == "1":
            role_id = prompt_int("Role ID")
            reqs = self._ctx.role_service.get_role_requirements(role_id)
            print(format_table(["Req ID", "Role", "Skill ID", "Skill Name", "Required Level"], [[r["requirement_id"], r["role_name"], r["skill_id"], r["skill_name"], r["required_level"]] for r in reqs]))
        elif sub == "2":
            role_id = prompt_int("Role ID")
            skill_id = prompt_int("Skill ID")
            level = prompt_int("Required Level (1-5)")
            req = self._ctx.role_service.add_role_skill_requirement(admin, role_id, skill_id, level)
            print(f"Assigned {req}")
        elif sub == "3":
            role_id = prompt_int("Role ID")
            skill_id = prompt_int("Skill ID")
            level = prompt_int("New Required Level (1-5)")
            req = self._ctx.role_service.update_role_skill_requirement(admin, role_id, skill_id, level)
            print(f"Updated {req}")
        else:
            print("Invalid sub-option.")

    def _course_management(self) -> None:
        admin = self._require_admin()
        print("\nCourse Management: [1] List Courses [2] Course Details & Seats [3] Create Course [4] Update Course")
        sub = input("Choose (1-4): ").strip()
        if sub == "1":
            courses = self._ctx.course_service.list_courses()
            print(format_table(["ID", "Code", "Title", "Capacity", "Active"], [[c.course_id, c.course_code, c.title, c.capacity, c.is_active] for c in courses]))
        elif sub == "2":
            cid = prompt_int("Course ID")
            details = self._ctx.course_service.get_course_details(cid)
            avail = details["availability"]
            print(f"\n{details['course']} | Available Seats: {avail['available_seats'] if avail else 'N/A'}")
            print(format_table(["Skill ID", "Skill Name", "Category"], [[s["skill_id"], s["skill_name"], s["category"]] for s in details["skills"]]))
        elif sub == "3":
            code = prompt_non_empty("Course Code (e.g., CRS-107)")
            title = prompt_non_empty("Course Title")
            cap = prompt_int("Capacity (> 0)")
            desc = prompt_optional("Description")
            course = self._ctx.course_service.create_course(admin, code, title, cap, desc)
            print(f"Created {course}")
        elif sub == "4":
            cid = prompt_int("Course ID")
            title = prompt_optional("New Title")
            desc = prompt_optional("New Description")
            cap = prompt_optional_int("New Capacity")
            updated = self._ctx.course_service.update_course(admin, cid, title=title, description=desc, capacity=cap)
            print(f"Updated {updated}")
        else:
            print("Invalid sub-option.")

    def _course_skill_mapping(self) -> None:
        admin = self._require_admin()
        cid = prompt_int("Course ID")
        sid = prompt_int("Skill ID to map")
        mapping = self._ctx.course_service.map_course_skill(admin, cid, sid)
        print(f"Mapped: {mapping}")

    def _enrolment_management(self) -> None:
        admin = self._require_admin()
        print("\nEnrolment Management: [1] Enrol Employee [2] Drop Enrolment [3] View Employee Enrolments")
        sub = input("Choose (1-3): ").strip()
        if sub == "1":
            emp_id = prompt_int("Employee ID")
            cid = prompt_int("Course ID")
            enr = self._ctx.enrolment_service.enrol_employee(admin, emp_id, cid)
            print(f"Created {enr}")
        elif sub == "2":
            enr_id = prompt_int("Enrolment ID to drop")
            result = self._ctx.enrolment_service.drop_enrolment(admin, enr_id)
            print(f"Dropped: {result['dropped']}")
            if result["promoted"] is not None:
                print(f"FIFO Waitlist Auto-Promoted: {result['promoted']}")
        elif sub == "3":
            emp_id = prompt_int("Employee ID")
            rows = self._ctx.enrolment_service.get_employee_enrolments(admin, emp_id)
            print(format_table(["Enrolment ID", "Course Code", "Title", "Status"], [[r["enrolment_id"], r["course_code"], r["course_title"], r["status"]] for r in rows]))
        else:
            print("Invalid sub-option.")

    def _record_completion(self) -> None:
        admin = self._require_admin()
        enr_id = prompt_int("Enrolment ID to mark COMPLETED")
        result = self._ctx.enrolment_service.complete_course(admin, enr_id)
        print(f"\nCompleted: {result['enrolment']}")
        print(
            format_table(
                ["Skill", "Previous Level", "Updated Level", "Increased?"],
                [
                    [u["skill_name"], u["previous_level"], u["new_level"], "YES" if u["increased"] else "MAXED (5)"]
                    for u in result["skill_updates"]
                ],
            )
        )

    def _view_waitlists(self) -> None:
        admin = self._require_admin()
        cid = prompt_optional_int("Filter by Course ID")
        rows = self._ctx.enrolment_service.get_waitlists(admin, course_id=cid)
        print(
            format_table(
                ["Position", "Enrolment ID", "Course", "Employee", "Waitlisted At"],
                [
                    [
                        r["waitlist_position"],
                        r["enrolment_id"],
                        f"{r['course_code']} - {r['course_title']}",
                        f"{r['employee_code']} - {r['employee_name']}",
                        str(r["enrolled_at"])[:19],
                    ]
                    for r in rows
                ],
            )
        )

    def _promote_waitlisted(self) -> None:
        admin = self._require_admin()
        cid = prompt_int("Course ID to promote earliest waitlisted learner")
        promoted = self._ctx.enrolment_service.promote_waitlisted_employee(admin, cid)
        print(f"Promoted to ENROLLED: {promoted}")
