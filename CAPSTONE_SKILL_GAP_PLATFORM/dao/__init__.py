"""Data Access Object (DAO) package exports."""

from dao.implementations import CourseDAO, EmployeeDAO, EnrolmentDAO, RoleDAO, SkillDAO
from dao.interfaces import ICourseDAO, IEmployeeDAO, IEnrolmentDAO, IRoleDAO, ISkillDAO

__all__ = [
    "IEmployeeDAO",
    "IRoleDAO",
    "ISkillDAO",
    "ICourseDAO",
    "IEnrolmentDAO",
    "EmployeeDAO",
    "RoleDAO",
    "SkillDAO",
    "CourseDAO",
    "EnrolmentDAO",
]
