"""Abstract DAO interface for Skill persistence."""

from abc import ABC, abstractmethod
from typing import List, Optional

import pyodbc

from entity.skill import Skill


class ISkillDAO(ABC):
    """Contract for Skill data access operations."""

    @abstractmethod
    def create(self, skill: Skill, cursor: Optional[pyodbc.Cursor] = None) -> Skill:
        """Persist a new Skill record and return it with generated skill_id."""

    @abstractmethod
    def get_by_id(self, skill_id: int) -> Optional[Skill]:
        """Fetch a Skill by primary key ID, or None if not found."""

    @abstractmethod
    def get_by_name(self, skill_name: str) -> Optional[Skill]:
        """Fetch a Skill by unique SkillName, or None if not found."""

    @abstractmethod
    def get_all(self) -> List[Skill]:
        """Return all skills ordered by SkillName."""

    @abstractmethod
    def update(self, skill: Skill, cursor: Optional[pyodbc.Cursor] = None) -> Skill:
        """Update an existing Skill record."""
