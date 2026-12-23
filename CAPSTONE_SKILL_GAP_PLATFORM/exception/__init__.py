"""Public exports for all custom platform exceptions."""

from exception.base_exception import SkillGapPlatformError
from exception.business_rule_exception import AuthorizationException, BusinessRuleException
from exception.course_full_exception import CourseFullException
from exception.duplicate_enrolment_exception import DuplicateEnrolmentException
from exception.invalid_skill_level_exception import InvalidSkillLevelException
from exception.not_found_exception import NotFoundException
from exception.validation_exception import ValidationException

__all__ = [
    "SkillGapPlatformError",
    "ValidationException",
    "NotFoundException",
    "InvalidSkillLevelException",
    "BusinessRuleException",
    "AuthorizationException",
    "DuplicateEnrolmentException",
    "CourseFullException",
]
