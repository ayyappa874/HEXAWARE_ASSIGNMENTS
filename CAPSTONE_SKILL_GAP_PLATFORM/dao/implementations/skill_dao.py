"""SQL Server DAO implementation for Skill."""

from typing import List, Optional

import pyodbc

from dao.implementations.base_dao import BaseSQLDAO
from dao.interfaces.skill_dao_interface import ISkillDAO
from entity.skill import Skill


class SkillDAO(BaseSQLDAO, ISkillDAO):
    """Handles SQL Server persistence for Skill entities."""

    @staticmethod
    def _map_skill(row: pyodbc.Row) -> Skill:
        return Skill(
            skill_id=int(row.SkillId),
            skill_name=row.SkillName,
            category=row.Category,
            description=row.Description,
            created_at=row.CreatedAt,
        )

    def create(self, skill: Skill, cursor: Optional[pyodbc.Cursor] = None) -> Skill:
        sql = """
            INSERT INTO dbo.Skill (SkillName, Category, Description)
            OUTPUT INSERTED.SkillId, INSERTED.SkillName, INSERTED.Category,
                   INSERTED.Description, INSERTED.CreatedAt
            VALUES (?, ?, ?);
        """
        return self._execute_returning_one(
            sql,
            (skill.skill_name, skill.category, skill.description),
            self._map_skill,
            cursor=cursor,
        )

    def get_by_id(self, skill_id: int) -> Optional[Skill]:
        sql = """
            SELECT SkillId, SkillName, Category, Description, CreatedAt
            FROM dbo.Skill
            WHERE SkillId = ?;
        """
        return self._fetch_one(sql, (skill_id,), self._map_skill)

    def get_by_name(self, skill_name: str) -> Optional[Skill]:
        sql = """
            SELECT SkillId, SkillName, Category, Description, CreatedAt
            FROM dbo.Skill
            WHERE LOWER(SkillName) = LOWER(?);
        """
        return self._fetch_one(sql, (skill_name.strip(),), self._map_skill)

    def get_all(self) -> List[Skill]:
        sql = """
            SELECT SkillId, SkillName, Category, Description, CreatedAt
            FROM dbo.Skill
            ORDER BY SkillName ASC;
        """
        return self._fetch_all(sql, (), self._map_skill)

    def update(self, skill: Skill, cursor: Optional[pyodbc.Cursor] = None) -> Skill:
        sql = """
            UPDATE dbo.Skill
            SET SkillName = ?, Category = ?, Description = ?
            OUTPUT INSERTED.SkillId, INSERTED.SkillName, INSERTED.Category,
                   INSERTED.Description, INSERTED.CreatedAt
            WHERE SkillId = ?;
        """
        return self._execute_returning_one(
            sql,
            (skill.skill_name, skill.category, skill.description, skill.skill_id),
            self._map_skill,
            cursor=cursor,
        )
