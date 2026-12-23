"""Abstract DAO interface for Role and RoleSkillRequirement persistence."""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

import pyodbc

from entity.role import Role
from entity.role_skill_requirement import RoleSkillRequirement


class IRoleDAO(ABC):
    """Contract for Role and RoleSkillRequirement data access operations."""

    @abstractmethod
    def create(self, role: Role, cursor: Optional[pyodbc.Cursor] = None) -> Role:
        """Persist a new Role record and return it with generated role_id."""

    @abstractmethod
    def get_by_id(self, role_id: int) -> Optional[Role]:
        """Fetch a Role by primary key ID, or None if not found."""

    @abstractmethod
    def get_by_name(self, role_name: str) -> Optional[Role]:
        """Fetch a Role by unique RoleName, or None if not found."""

    @abstractmethod
    def get_all(self) -> List[Role]:
        """Return all organizational roles ordered by RoleName."""

    @abstractmethod
    def update(self, role: Role, cursor: Optional[pyodbc.Cursor] = None) -> Role:
        """Update an existing Role record."""

    @abstractmethod
    def get_skill_requirement(
        self, role_id: int, skill_id: int
    ) -> Optional[RoleSkillRequirement]:
        """Fetch a RoleSkillRequirement mapping by role_id and skill_id."""

    @abstractmethod
    def add_skill_requirement(
        self,
        requirement: RoleSkillRequirement,
        cursor: Optional[pyodbc.Cursor] = None,
    ) -> RoleSkillRequirement:
        """Insert a new RoleSkillRequirement mapping."""

    @abstractmethod
    def update_skill_requirement(
        self,
        requirement: RoleSkillRequirement,
        cursor: Optional[pyodbc.Cursor] = None,
    ) -> RoleSkillRequirement:
        """Update an existing RoleSkillRequirement's required_level."""

    @abstractmethod
    def get_role_skill_requirements(self, role_id: int) -> List[Dict[str, Any]]:
        """Return all required skills (joined with Skill) for role_id."""

    @abstractmethod
    def get_most_required_skills_report(self) -> List[Dict[str, Any]]:
        """Return R3 report rows: skill demand count, average level, and rank."""
