"""SQL Server DAO implementation for Course and CourseSkill."""

from typing import Any, Dict, List, Optional

import pyodbc

from dao.implementations.base_dao import BaseSQLDAO
from dao.interfaces.course_dao_interface import ICourseDAO
from entity.course import Course
from entity.course_skill import CourseSkill


class CourseDAO(BaseSQLDAO, ICourseDAO):
    """Handles SQL Server persistence, course-skill joins, and availability queries."""

    @staticmethod
    def _map_course(row: pyodbc.Row) -> Course:
        return Course(
            course_id=int(row.CourseId),
            course_code=row.CourseCode,
            title=row.Title,
            description=row.Description,
            capacity=int(row.Capacity),
            is_active=bool(row.IsActive),
            created_at=row.CreatedAt,
        )

    @staticmethod
    def _map_course_skill(row: pyodbc.Row) -> CourseSkill:
        return CourseSkill(
            course_skill_id=int(row.CourseSkillId),
            course_id=int(row.CourseId),
            skill_id=int(row.SkillId),
        )

    def create(self, course: Course, cursor: Optional[pyodbc.Cursor] = None) -> Course:
        sql = """
            INSERT INTO dbo.Course (CourseCode, Title, Description, Capacity, IsActive)
            OUTPUT INSERTED.CourseId, INSERTED.CourseCode, INSERTED.Title,
                   INSERTED.Description, INSERTED.Capacity, INSERTED.IsActive, INSERTED.CreatedAt
            VALUES (?, ?, ?, ?, ?);
        """
        params = (
            course.course_code,
            course.title,
            course.description,
            course.capacity,
            1 if course.is_active else 0,
        )
        return self._execute_returning_one(sql, params, self._map_course, cursor=cursor)

    def get_by_id(
        self,
        course_id: int,
        cursor: Optional[pyodbc.Cursor] = None,
        lock_for_update: bool = False,
    ) -> Optional[Course]:
        lock_hint = "WITH (UPDLOCK, HOLDLOCK)" if lock_for_update else ""
        sql = f"""
            SELECT CourseId, CourseCode, Title, Description, Capacity, IsActive, CreatedAt
            FROM dbo.Course {lock_hint}
            WHERE CourseId = ?;
        """
        return self._fetch_one(sql, (course_id,), self._map_course, cursor=cursor)

    def get_by_code(self, course_code: str) -> Optional[Course]:
        sql = """
            SELECT CourseId, CourseCode, Title, Description, Capacity, IsActive, CreatedAt
            FROM dbo.Course
            WHERE CourseCode = ?;
        """
        return self._fetch_one(sql, (course_code.strip().upper(),), self._map_course)

    def get_all(self, active_only: bool = False) -> List[Course]:
        where_clause = "WHERE IsActive = 1" if active_only else ""
        sql = f"""
            SELECT CourseId, CourseCode, Title, Description, Capacity, IsActive, CreatedAt
            FROM dbo.Course
            {where_clause}
            ORDER BY CourseCode ASC;
        """
        return self._fetch_all(sql, (), self._map_course)

    def update(self, course: Course, cursor: Optional[pyodbc.Cursor] = None) -> Course:
        sql = """
            UPDATE dbo.Course
            SET Title = ?, Description = ?, Capacity = ?, IsActive = ?
            OUTPUT INSERTED.CourseId, INSERTED.CourseCode, INSERTED.Title,
                   INSERTED.Description, INSERTED.Capacity, INSERTED.IsActive, INSERTED.CreatedAt
            WHERE CourseId = ?;
        """
        params = (
            course.title,
            course.description,
            course.capacity,
            1 if course.is_active else 0,
            course.course_id,
        )
        return self._execute_returning_one(sql, params, self._map_course, cursor=cursor)

    def get_course_skill(self, course_id: int, skill_id: int) -> Optional[CourseSkill]:
        sql = """
            SELECT CourseSkillId, CourseId, SkillId
            FROM dbo.CourseSkill
            WHERE CourseId = ? AND SkillId = ?;
        """
        return self._fetch_one(sql, (course_id, skill_id), self._map_course_skill)

    def add_course_skill(
        self,
        course_skill: CourseSkill,
        cursor: Optional[pyodbc.Cursor] = None,
    ) -> CourseSkill:
        sql = """
            INSERT INTO dbo.CourseSkill (CourseId, SkillId)
            OUTPUT INSERTED.CourseSkillId, INSERTED.CourseId, INSERTED.SkillId
            VALUES (?, ?);
        """
        return self._execute_returning_one(
            sql,
            (course_skill.course_id, course_skill.skill_id),
            self._map_course_skill,
            cursor=cursor,
        )

    def get_course_skills(
        self, course_id: int, cursor: Optional[pyodbc.Cursor] = None
    ) -> List[Dict[str, Any]]:
        sql = """
            SELECT
                cs.CourseSkillId AS course_skill_id,
                cs.CourseId AS course_id,
                s.SkillId AS skill_id,
                s.SkillName AS skill_name,
                s.Category AS category
            FROM dbo.CourseSkill AS cs
            INNER JOIN dbo.Skill AS s
                ON cs.SkillId = s.SkillId
            WHERE cs.CourseId = ?
            ORDER BY s.SkillName ASC;
        """
        return self._fetch_dicts(sql, (course_id,), cursor=cursor)

    def get_courses_for_skill_ids(self, skill_ids: List[int]) -> List[Dict[str, Any]]:
        if not skill_ids:
            return []
        placeholders = ", ".join("?" for _ in skill_ids)
        sql = f"""
            SELECT DISTINCT
                v.CourseId AS course_id,
                v.CourseCode AS course_code,
                v.Title AS title,
                v.Capacity AS capacity,
                v.AvailableSeats AS available_seats,
                s.SkillId AS skill_id,
                s.SkillName AS skill_name
            FROM dbo.CourseSkill AS cs
            INNER JOIN dbo.Skill AS s
                ON cs.SkillId = s.SkillId
            INNER JOIN dbo.vw_CourseAvailability AS v
                ON cs.CourseId = v.CourseId
            WHERE v.IsActive = 1
              AND cs.SkillId IN ({placeholders})
            ORDER BY v.AvailableSeats DESC, v.CourseCode ASC, s.SkillName ASC;
        """
        return self._fetch_dicts(sql, tuple(skill_ids))

    def get_course_availability(self, course_id: int) -> Optional[Dict[str, Any]]:
        sql = """
            SELECT
                CourseId AS course_id,
                CourseCode AS course_code,
                Title AS title,
                Capacity AS capacity,
                IsActive AS is_active,
                TotalEnrolments AS total_enrolments,
                ActiveEnrolments AS active_enrolments,
                WaitlistedEnrolments AS waitlisted_enrolments,
                CompletedEnrolments AS completed_enrolments,
                DroppedEnrolments AS dropped_enrolments,
                AvailableSeats AS available_seats
            FROM dbo.vw_CourseAvailability
            WHERE CourseId = ?;
        """
        rows = self._fetch_dicts(sql, (course_id,))
        return rows[0] if rows else None

    def get_course_completion_report(self) -> List[Dict[str, Any]]:
        sql = """
            SELECT
                v.CourseId AS course_id,
                v.CourseCode AS course_code,
                v.Title AS course_name,
                v.Capacity AS capacity,
                v.TotalEnrolments AS total_enrolments,
                v.CompletedEnrolments AS completed_enrolments,
                v.ActiveEnrolments AS active_enrolments,
                v.WaitlistedEnrolments AS waitlisted_enrolments,
                v.AvailableSeats AS available_seats,
                CAST(
                    ISNULL(
                        (CAST(v.CompletedEnrolments AS DECIMAL(10, 2)) * 100.0)
                        / NULLIF(v.TotalEnrolments, 0),
                        0.00
                    ) AS DECIMAL(5, 2)
                ) AS completion_percentage
            FROM dbo.vw_CourseAvailability AS v
            ORDER BY completion_percentage DESC, v.TotalEnrolments DESC, v.CourseCode ASC;
        """
        return self._fetch_dicts(sql)
