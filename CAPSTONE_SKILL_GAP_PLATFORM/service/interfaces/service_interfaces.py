"""Abstract Base Class service contracts for the Skill-Gap platform."""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from entity.course import Course
from entity.course_skill import CourseSkill
from entity.employee import Employee
from entity.employee_skill import EmployeeSkill
from entity.enrolment import Enrolment
from entity.role import Role
from entity.role_skill_requirement import RoleSkillRequirement
from entity.skill import Skill


class IEmployeeService(ABC):
    """Contract for employee authentication, profile management, and skills."""

    @abstractmethod
    def authenticate(self, identifier: str, plain_password: str) -> Employee:
        """Authenticate an employee by email or EmployeeCode and password."""

    @abstractmethod
    def register_employee(
        self,
        actor: Employee,
        employee_code: str,
        full_name: str,
        email: str,
        plain_password: str,
        role_id: int,
        user_role: str = "EMPLOYEE",
        manager_id: Optional[int] = None,
    ) -> Employee:
        """Register a new employee (L&D Admin only)."""

    @abstractmethod
    def get_employee_details(
        self, actor: Employee, employee_id: int
    ) -> Dict[str, Any]:
        """Return employee profile details subject to RBAC scope."""

    @abstractmethod
    def list_accessible_employees(self, actor: Employee) -> List[Employee]:
        """Return employees visible to the current user based on role."""

    @abstractmethod
    def update_employee(
        self,
        actor: Employee,
        employee_id: int,
        full_name: Optional[str] = None,
        email: Optional[str] = None,
        role_id: Optional[int] = None,
        user_role: Optional[str] = None,
        manager_id: Optional[int] = None,
        is_active: Optional[bool] = None,
    ) -> Employee:
        """Update employee attributes (L&D Admin only)."""

    @abstractmethod
    def assign_role(
        self, actor: Employee, employee_id: int, role_id: int
    ) -> Employee:
        """Assign an employee to an organizational role (L&D Admin only)."""

    @abstractmethod
    def add_employee_skill(
        self, actor: Employee, employee_id: int, skill_id: int, level: int
    ) -> EmployeeSkill:
        """Add an initial baseline skill to an employee profile (L&D Admin only)."""

    @abstractmethod
    def update_employee_skill(
        self, actor: Employee, employee_id: int, skill_id: int, new_level: int
    ) -> EmployeeSkill:
        """Update an employee skill (enforces BR3: no direct proficiency increase)."""

    @abstractmethod
    def get_employee_skills(
        self, actor: Employee, employee_id: int
    ) -> List[Dict[str, Any]]:
        """Return all skills held by employee_id subject to RBAC scope."""

    @abstractmethod
    def submit_employee_request(
        self,
        employee_code: str,
        full_name: str,
        email: str,
        plain_password: str,
        role_id: int,
        user_role: str = "EMPLOYEE",
        manager_id: Optional[int] = None,
        requested_by: str = "SELF",
    ) -> Dict[str, Any]:
        """Submit a new employee account request pending L&D Admin approval."""

    @abstractmethod
    def list_pending_employee_requests(self, actor: Employee) -> List[Dict[str, Any]]:
        """Return all PENDING employee requests (L&D Admin only)."""

    @abstractmethod
    def approve_employee_request(self, actor: Employee, request_id: int) -> Employee:
        """Approve a pending request and insert the employee into dbo.Employee."""

    @abstractmethod
    def reject_employee_request(
        self, actor: Employee, request_id: int
    ) -> Dict[str, Any]:
        """Reject a pending employee registration request (L&D Admin only)."""


class IRoleService(ABC):
    """Contract for organizational role and requirement management."""

    @abstractmethod
    def create_role(
        self, actor: Employee, role_name: str, description: Optional[str] = None
    ) -> Role:
        """Create a new organizational role (L&D Admin only)."""

    @abstractmethod
    def get_role(self, role_id: int) -> Role:
        """Fetch a role by ID or raise NotFoundException."""

    @abstractmethod
    def list_roles(self) -> List[Role]:
        """Return all organizational roles."""

    @abstractmethod
    def update_role(
        self,
        actor: Employee,
        role_id: int,
        role_name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> Role:
        """Update a role's name or description (L&D Admin only)."""

    @abstractmethod
    def add_role_skill_requirement(
        self, actor: Employee, role_id: int, skill_id: int, required_level: int
    ) -> RoleSkillRequirement:
        """Assign a new required skill (1–5) to a role, preventing duplicates."""

    @abstractmethod
    def update_role_skill_requirement(
        self, actor: Employee, role_id: int, skill_id: int, required_level: int
    ) -> RoleSkillRequirement:
        """Update the required level (1–5) for an existing role-skill mapping."""

    @abstractmethod
    def get_role_requirements(self, role_id: int) -> List[Dict[str, Any]]:
        """List required skills and levels for a role."""


class ISkillService(ABC):
    """Contract for skill catalog management."""

    @abstractmethod
    def create_skill(
        self,
        actor: Employee,
        skill_name: str,
        category: str,
        description: Optional[str] = None,
    ) -> Skill:
        """Create a new skill (L&D Admin only)."""

    @abstractmethod
    def get_skill(self, skill_id: int) -> Skill:
        """Fetch a skill by ID or raise NotFoundException."""

    @abstractmethod
    def list_skills(self) -> List[Skill]:
        """Return all catalog skills."""

    @abstractmethod
    def update_skill(
        self,
        actor: Employee,
        skill_id: int,
        skill_name: Optional[str] = None,
        category: Optional[str] = None,
        description: Optional[str] = None,
    ) -> Skill:
        """Update a skill (L&D Admin only)."""


class ISkillGapService(ABC):
    """Contract for calculating employee skill gaps and recommending courses."""

    @abstractmethod
    def calculate_skill_gap(
        self,
        actor: Employee,
        employee_id: int,
        target_role_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Compute FR3 skill gap report and course recommendations for an employee."""


class ICourseService(ABC):
    """Contract for course catalog, capacity, and skill-mapping management."""

    @abstractmethod
    def create_course(
        self,
        actor: Employee,
        course_code: str,
        title: str,
        capacity: int,
        description: Optional[str] = None,
    ) -> Course:
        """Create a new training course (L&D Admin only)."""

    @abstractmethod
    def get_course(self, course_id: int) -> Course:
        """Fetch a course by ID or raise NotFoundException."""

    @abstractmethod
    def list_courses(self, active_only: bool = False) -> List[Course]:
        """Return courses."""

    @abstractmethod
    def update_course(
        self,
        actor: Employee,
        course_id: int,
        title: Optional[str] = None,
        description: Optional[str] = None,
        capacity: Optional[int] = None,
        is_active: Optional[bool] = None,
    ) -> Course:
        """Update course metadata or capacity (L&D Admin only)."""

    @abstractmethod
    def map_course_skill(
        self, actor: Employee, course_id: int, skill_id: int
    ) -> CourseSkill:
        """Map a skill to a course without creating duplicate mappings."""

    @abstractmethod
    def get_course_details(self, course_id: int) -> Dict[str, Any]:
        """Return course metadata, seat availability, and mapped skills."""


class IEnrolmentService(ABC):
    """Contract for course enrolment, waitlists, drops, and completion."""

    @abstractmethod
    def enrol_employee(
        self, actor: Employee, employee_id: int, course_id: int
    ) -> Enrolment:
        """Enrol an employee or waitlist when full (BR1, BR2)."""

    @abstractmethod
    def drop_enrolment(
        self, actor: Employee, enrolment_id: int
    ) -> Dict[str, Any]:
        """Drop an enrolled/waitlisted enrolment and promote FIFO waitlist if freed."""

    @abstractmethod
    def promote_waitlisted_employee(
        self, actor: Employee, course_id: int
    ) -> Enrolment:
        """Promote the earliest waitlisted employee if a seat is available."""

    @abstractmethod
    def complete_course(
        self, actor: Employee, enrolment_id: int
    ) -> Dict[str, Any]:
        """Complete an ENROLLED course and boost mapped skills atomically (FR5, BR3, BR4)."""

    @abstractmethod
    def get_employee_enrolments(
        self, actor: Employee, employee_id: int
    ) -> List[Dict[str, Any]]:
        """List enrolments for an employee subject to RBAC."""

    @abstractmethod
    def get_waitlists(
        self, actor: Employee, course_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """List waitlisted enrolments in FIFO order (L&D Admin only)."""

    @abstractmethod
    def get_team_learning_progress(
        self, actor: Employee, manager_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Return learning progress for a manager's direct reports."""


class IReportService(ABC):
    """Contract for mandatory analytical reports R1, R2, and R3."""

    @abstractmethod
    def generate_r1_skill_gap_report(
        self, actor: Employee, employee_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Generate R1: Skill Gap per Employee."""

    @abstractmethod
    def generate_r2_course_completion_report(
        self, actor: Employee
    ) -> List[Dict[str, Any]]:
        """Generate R2: Course Completion Rate."""

    @abstractmethod
    def generate_r3_most_required_skills_report(
        self, actor: Employee
    ) -> List[Dict[str, Any]]:
        """Generate R3: Most Required Skills Across Roles."""
