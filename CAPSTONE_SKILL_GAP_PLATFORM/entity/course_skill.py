"""CourseSkill domain entity linking courses to the skills they teach."""

from typing import Optional

from util.validators import validate_optional_positive_int, validate_positive_int


class CourseSkill:
    """Represents a mapping between a course and a skill taught by that course."""

    def __init__(
        self,
        course_id: int,
        skill_id: int,
        course_skill_id: Optional[int] = None,
    ) -> None:
        self.course_skill_id = course_skill_id
        self.course_id = course_id
        self.skill_id = skill_id

    @property
    def course_skill_id(self) -> Optional[int]:
        return self._course_skill_id

    @course_skill_id.setter
    def course_skill_id(self, value: Optional[int]) -> None:
        self._course_skill_id = validate_optional_positive_int(value, "CourseSkillId")

    @property
    def course_id(self) -> int:
        return self._course_id

    @course_id.setter
    def course_id(self, value: int) -> None:
        self._course_id = validate_positive_int(value, "CourseId")

    @property
    def skill_id(self) -> int:
        return self._skill_id

    @skill_id.setter
    def skill_id(self, value: int) -> None:
        self._skill_id = validate_positive_int(value, "SkillId")

    def __repr__(self) -> str:
        return (
            f"CourseSkill(course_skill_id={self._course_skill_id!r}, "
            f"course_id={self._course_id!r}, skill_id={self._skill_id!r})"
        )

    def __str__(self) -> str:
        return f"Course #{self._course_id} teaches Skill #{self._skill_id}"
