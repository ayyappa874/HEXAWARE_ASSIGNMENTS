"""Public exports for DAO abstract base class interfaces."""

from dao.interfaces.course_dao_interface import ICourseDAO
from dao.interfaces.employee_dao_interface import IEmployeeDAO
from dao.interfaces.enrolment_dao_interface import IEnrolmentDAO
from dao.interfaces.role_dao_interface import IRoleDAO
from dao.interfaces.skill_dao_interface import ISkillDAO

__all__ = [
    "IEmployeeDAO",
    "IRoleDAO",
    "ISkillDAO",
    "ICourseDAO",
    "IEnrolmentDAO",
]
