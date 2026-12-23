"""SQL Server DAO implementation for Role and RoleSkillRequirement."""

from typing import Any, Dict, List, Optional

import pyodbc

from dao.implementations.base_dao import BaseSQLDAO
from dao.interfaces.role_dao_interface import IRoleDAO
from entity.role import Role
from entity.role_skill_requirement import RoleSkillRequirement


class RoleDAO(BaseSQLDAO, IRoleDAO):
    """Handles SQL Server persistence and reporting queries for Role entities."""

    @staticmethod
    def _map_role(row: pyodbc.Row) -> Role:
        return Role(
            role_id=int(row.RoleId),
            role_name=row.RoleName,
            description=row.Description,
            created_at=row.CreatedAt,
        )

    @staticmethod
    def _map_requirement(row: pyodbc.Row) -> RoleSkillRequirement:
        return RoleSkillRequirement(
            requirement_id=int(row.RequirementId),
            role_id=int(row.RoleId),
            skill_id=int(row.SkillId),
            required_level=int(row.RequiredLevel),
        )

    def create(self, role: Role, cursor: Optional[pyodbc.Cursor] = None) -> Role:
        sql = """
            INSERT INTO dbo.Role (RoleName, Description)
            OUTPUT INSERTED.RoleId, INSERTED.RoleName, INSERTED.Description, INSERTED.CreatedAt
            VALUES (?, ?);
        """
        return self._execute_returning_one(
            sql, (role.role_name, role.description), self._map_role, cursor=cursor
        )

    def get_by_id(self, role_id: int) -> Optional[Role]:
        sql = """
            SELECT RoleId, RoleName, Description, CreatedAt
            FROM dbo.Role
            WHERE RoleId = ?;
        """
        return self._fetch_one(sql, (role_id,), self._map_role)

    def get_by_name(self, role_name: str) -> Optional[Role]:
        sql = """
            SELECT RoleId, RoleName, Description, CreatedAt
            FROM dbo.Role
            WHERE LOWER(RoleName) = LOWER(?);
        """
        return self._fetch_one(sql, (role_name.strip(),), self._map_role)

    def get_all(self) -> List[Role]:
        sql = """
            SELECT RoleId, RoleName, Description, CreatedAt
            FROM dbo.Role
            ORDER BY RoleName ASC;
        """
        return self._fetch_all(sql, (), self._map_role)

    def update(self, role: Role, cursor: Optional[pyodbc.Cursor] = None) -> Role:
        sql = """
            UPDATE dbo.Role
            SET RoleName = ?, Description = ?
            OUTPUT INSERTED.RoleId, INSERTED.RoleName, INSERTED.Description, INSERTED.CreatedAt
            WHERE RoleId = ?;
        """
        return self._execute_returning_one(
            sql,
            (role.role_name, role.description, role.role_id),
            self._map_role,
            cursor=cursor,
        )

    def get_skill_requirement(
        self, role_id: int, skill_id: int
    ) -> Optional[RoleSkillRequirement]:
        sql = """
            SELECT RequirementId, RoleId, SkillId, RequiredLevel
            FROM dbo.RoleSkillRequirement
            WHERE RoleId = ? AND SkillId = ?;
        """
        return self._fetch_one(sql, (role_id, skill_id), self._map_requirement)

    def add_skill_requirement(
        self,
        requirement: RoleSkillRequirement,
        cursor: Optional[pyodbc.Cursor] = None,
    ) -> RoleSkillRequirement:
        sql = """
            INSERT INTO dbo.RoleSkillRequirement (RoleId, SkillId, RequiredLevel)
            OUTPUT INSERTED.RequirementId, INSERTED.RoleId, INSERTED.SkillId, INSERTED.RequiredLevel
            VALUES (?, ?, ?);
        """
        return self._execute_returning_one(
            sql,
            (requirement.role_id, requirement.skill_id, requirement.required_level),
            self._map_requirement,
            cursor=cursor,
        )

    def update_skill_requirement(
        self,
        requirement: RoleSkillRequirement,
        cursor: Optional[pyodbc.Cursor] = None,
    ) -> RoleSkillRequirement:
        sql = """
            UPDATE dbo.RoleSkillRequirement
            SET RequiredLevel = ?
            OUTPUT INSERTED.RequirementId, INSERTED.RoleId, INSERTED.SkillId, INSERTED.RequiredLevel
            WHERE RoleId = ? AND SkillId = ?;
        """
        return self._execute_returning_one(
            sql,
            (requirement.required_level, requirement.role_id, requirement.skill_id),
            self._map_requirement,
            cursor=cursor,
        )

    def get_role_skill_requirements(self, role_id: int) -> List[Dict[str, Any]]:
        sql = """
            SELECT
                rsr.RequirementId AS requirement_id,
                rsr.RoleId AS role_id,
                r.RoleName AS role_name,
                s.SkillId AS skill_id,
                s.SkillName AS skill_name,
                s.Category AS category,
                rsr.RequiredLevel AS required_level
            FROM dbo.RoleSkillRequirement AS rsr
            INNER JOIN dbo.Role AS r
                ON rsr.RoleId = r.RoleId
            INNER JOIN dbo.Skill AS s
                ON rsr.SkillId = s.SkillId
            WHERE rsr.RoleId = ?
            ORDER BY s.SkillName ASC;
        """
        return self._fetch_dicts(sql, (role_id,))

    def get_most_required_skills_report(self) -> List[Dict[str, Any]]:
        sql = """
            SELECT
                s.SkillId AS skill_id,
                s.SkillName AS skill_name,
                s.Category AS category,
                COUNT(rsr.RoleId) AS roles_requiring_skill,
                CAST(AVG(CAST(rsr.RequiredLevel AS DECIMAL(5, 2))) AS DECIMAL(5, 2))
                    AS avg_required_proficiency,
                DENSE_RANK() OVER (
                    ORDER BY
                        COUNT(rsr.RoleId) DESC,
                        AVG(CAST(rsr.RequiredLevel AS DECIMAL(5, 2))) DESC,
                        s.SkillName ASC
                ) AS skill_rank
            FROM dbo.Skill AS s
            INNER JOIN dbo.RoleSkillRequirement AS rsr
                ON s.SkillId = rsr.SkillId
            GROUP BY s.SkillId, s.SkillName, s.Category
            ORDER BY skill_rank ASC, s.SkillName ASC;
        """
        return self._fetch_dicts(sql)
