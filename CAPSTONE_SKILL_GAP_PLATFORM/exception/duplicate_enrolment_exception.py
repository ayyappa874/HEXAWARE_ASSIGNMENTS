"""Exception raised when an employee attempts to enrol in the same course twice."""

from exception.business_rule_exception import BusinessRuleException


class DuplicateEnrolmentException(BusinessRuleException):
    """Raised when violating BR2 (one enrolment per employee and course)."""

    def __init__(self, employee_id: int, course_id: int) -> None:
        super().__init__(
            message=(
                f"Employee ID {employee_id} is already enrolled or waitlisted "
                f"for Course ID {course_id}."
            ),
            error_code="DUPLICATE_ENROLMENT",
        )
        self.employee_id = employee_id
        self.course_id = course_id
