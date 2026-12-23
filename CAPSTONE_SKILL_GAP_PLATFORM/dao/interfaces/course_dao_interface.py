"""Abstract DAO interface for Course and CourseSkill persistence."""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

import pyodbc

from entity.course import Course
from entity.course_skill import CourseSkill


class ICourseDAO(ABC):
    """Contract for Course and CourseSkill data access operations."""

    @abstractmethod
    def create(self, course: Course, cursor: Optional[pyodbc.Cursor] = None) -> Course:
        """Persist a new Course record and return it with generated course_id."""

    @abstractmethod
    def get_by_id(
        self,
        course_id: int,
        cursor: Optional[pyodbc.Cursor] = None,
        lock_for_update: bool = False,
    ) -> Optional[Course]:
        """Fetch a Course by ID, optionally acquiring an update lock inside a transaction."""

    @abstractmethod
    def get_by_code(self, course_code: str) -> Optional[Course]:
        """Fetch a Course by unique CourseCode, or None if not found."""

    @abstractmethod
    def get_all(self, active_only: bool = False) -> List[Course]:
        """Return all courses (or only active ones) ordered by CourseCode."""

    @abstractmethod
    def update(self, course: Course, cursor: Optional[pyodbc.Cursor] = None) -> Course:
        """Update an existing Course record."""

    @abstractmethod
    def get_course_skill(self, course_id: int, skill_id: int) -> Optional[CourseSkill]:
        """Fetch a CourseSkill mapping by course_id and skill_id."""

    @abstractmethod
    def add_course_skill(
        self,
        course_skill: CourseSkill,
        cursor: Optional[pyodbc.Cursor] = None,
    ) -> CourseSkill:
        """Map a skill to a course."""

    @abstractmethod
    def get_course_skills(
        self, course_id: int, cursor: Optional[pyodbc.Cursor] = None
    ) -> List[Dict[str, Any]]:
        """Return all skills taught by course_id."""

    @abstractmethod
    def get_courses_for_skill_ids(self, skill_ids: List[int]) -> List[Dict[str, Any]]:
        """Return active courses (with available seats) mapped to any skill in skill_ids."""

    @abstractmethod
    def get_course_availability(self, course_id: int) -> Optional[Dict[str, Any]]:
        """Return seat availability metrics for a course from vw_CourseAvailability."""

    @abstractmethod
    def get_course_completion_report(self) -> List[Dict[str, Any]]:
        """Return R2 report rows: course enrolment counts and completion percentages."""
