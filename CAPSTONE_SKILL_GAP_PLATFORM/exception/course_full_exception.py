"""Exception raised when a course has no available seats for direct enrolment/promotion."""

from exception.business_rule_exception import BusinessRuleException


class CourseFullException(BusinessRuleException):
    """Raised when attempting to assign an active seat in a full course."""

    def __init__(self, course_id: int) -> None:
        super().__init__(
            message=f"Course ID {course_id} has reached full capacity; no seats available.",
            error_code="COURSE_FULL",
        )
        self.course_id = course_id
