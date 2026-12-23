"""Main console application loop and user authentication."""

from getpass import getpass
import sys

from exception import AuthorizationException, SkillGapPlatformError, ValidationException
from main.admin_menu import AdminPortalMenu
from main.employee_menu import EmployeePortalMenu
from main.manager_menu import ManagerPortalMenu
from main.menu import (
    ActivityLogMenu,
    ApplicationContext,
    ReportsMenu,
    prompt_and_submit_employee_request,
    prompt_non_empty,
    run_safe_action,
)


class SkillGapCLIApp:
    """Menu-driven console application for the Skill-Gap Learning Platform."""

    def __init__(self, ctx: ApplicationContext) -> None:
        self._ctx = ctx
        self._employee_menu = EmployeePortalMenu(ctx)
        self._manager_menu = ManagerPortalMenu(ctx)
        self._admin_menu = AdminPortalMenu(ctx)
        self._reports_menu = ReportsMenu(ctx)
        self._logs_menu = ActivityLogMenu(ctx)

    def _login(self) -> bool:
        """Authenticate an employee, manager, or L&D Admin (returns False on quit)."""
        print("\n==============================================")
        print(" SKILL-GAP AND UPSKILLING LEARNING PLATFORM")
        print("==============================================")
        print("Login (Accounts: EMP-101 / ayyappa874@gmail.com Admin, EMP-102 Manager, EMP-104 Employee)")
        print("Type 'register' to request a new employee account, or 'exit' to quit.")

        while True:
            identifier = prompt_non_empty("Employee Code or Email")
            if identifier.lower() == "exit":
                return False
            if identifier.lower() == "register":
                run_safe_action(lambda: prompt_and_submit_employee_request(self._ctx))
                continue

            password = (
                getpass("Password: ")
                if sys.stdin.isatty()
                else input("Password: ")
            )
            try:
                user = self._ctx.employee_service.authenticate(identifier, password)
                self._ctx.current_user = user
                print(
                    f"\nWelcome, {user.full_name} [{user.employee_code} | Role: {user.user_role}]!"
                )
                return True
            except (AuthorizationException, ValidationException) as exc:
                print(f"[Login Failed] {exc.message}")
            except SkillGapPlatformError as exc:
                print(f"[Database Error] {exc.message}")
                return False

    def run(self) -> None:
        """Start the interactive menu loop until Exit is chosen."""
        try:
            if not self._login():
                print("Goodbye!")
                return

            while True:
                user = self._ctx.current_user
                assert user is not None
                print("\n==============================================")
                print(" SKILL-GAP AND UPSKILLING LEARNING PLATFORM")
                print("==============================================")
                print(f"Logged in: {user.employee_code} ({user.full_name} - {user.user_role})\n")
                print("1. Employee Portal")
                print("2. Manager Portal")
                print("3. L&D Admin Portal")
                print("4. Reports")
                print("5. MongoDB Activity Logs")
                print("6. Exit")
                print("(Tip: Enter 'S' to switch user)")

                choice = input("\nSelect an option (1-6 or S): ").strip().upper()
                if choice == "1":
                    self._employee_menu.show()
                elif choice == "2":
                    self._manager_menu.show()
                elif choice == "3":
                    self._admin_menu.show()
                elif choice == "4":
                    self._reports_menu.show()
                elif choice == "5":
                    self._logs_menu.show()
                elif choice == "S":
                    if not self._login():
                        print("Goodbye!")
                        return
                elif choice == "6":
                    print("Exiting Skill-Gap and Upskilling Learning Platform. Goodbye!")
                    return
                else:
                    print("Invalid choice. Please enter 1-6 or S.")
        except (KeyboardInterrupt, EOFError):
            print("\nSession terminated gracefully. Goodbye!")
