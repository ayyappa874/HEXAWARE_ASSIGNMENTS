"""Shared pytest fixtures, in-memory test doubles, and isolated test DB helpers."""

from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Iterator, List, Optional, Tuple

import pytest

from dao.interfaces.course_dao_interface import ICourseDAO
from dao.interfaces.employee_dao_interface import IEmployeeDAO
from dao.interfaces.enrolment_dao_interface import IEnrolmentDAO
from dao.interfaces.role_dao_interface import IRoleDAO
from dao.interfaces.skill_dao_interface import ISkillDAO
from entity.course import Course
from entity.course_skill import CourseSkill
from entity.employee import Employee
from entity.employee_skill import EmployeeSkill
from entity.enrolment import Enrolment
from entity.role import Role
from entity.role_skill_requirement import RoleSkillRequirement
from entity.skill import Skill
from logging_service.activity_log_service import ActivityLogService
from logging_service.activity_logger import ActivityLogger
from service.implementations.course_service import CourseService
from service.implementations.employee_service import EmployeeService
from service.implementations.enrolment_service import EnrolmentService
from service.implementations.report_service import ReportService
from service.implementations.role_service import RoleService
from service.implementations.skill_gap_service import SkillGapService
from service.implementations.skill_service import SkillService
from util.constants import (
    ROLE_EMPLOYEE,
    ROLE_LD_ADMIN,
    ROLE_MANAGER,
    STATUS_COMPLETED,
    STATUS_DROPPED,
    STATUS_ENROLLED,
    STATUS_WAITLISTED,
)
from util.security import hash_password


class FakeTransactionManager:
    """In-memory transaction manager simulating commit/rollback context boundaries."""

    @contextmanager
    def transaction(
        self, isolation_level: Optional[str] = None
    ) -> Iterator[Tuple[None, None]]:
        yield None, None


class InMemoryInsertResult:
    """Mimics PyMongo InsertOneResult."""

    def __init__(self, inserted_id: str) -> None:
        self.inserted_id = inserted_id


class InMemoryCursor:
    """Mimics PyMongo Cursor supporting sort() and limit()."""

    def __init__(self, docs: List[Dict[str, Any]]) -> None:
        self._docs = list(docs)

    def sort(self, key: str, direction: int) -> "InMemoryCursor":
        self._docs.sort(key=lambda d: d.get(key), reverse=(direction < 0))
        return self

    def limit(self, count: int) -> "InMemoryCursor":
        self._docs = self._docs[:count]
        return self

    def __iter__(self) -> Iterator[Dict[str, Any]]:
        return iter(self._docs)


class InMemoryMongoCollection:
    """Lightweight in-memory replacement for a PyMongo activity_logs collection."""

    def __init__(self) -> None:
        self.documents: List[Dict[str, Any]] = []
        self._seq = 1

    def insert_one(self, document: Dict[str, Any]) -> InMemoryInsertResult:
        stored = dict(document)
        stored_id = f"mock-oid-{self._seq}"
        stored["_id"] = stored_id
        self._seq += 1
        self.documents.append(stored)
        return InMemoryInsertResult(stored_id)

    def find(self, query: Dict[str, Any]) -> InMemoryCursor:
        matched: List[Dict[str, Any]] = []
        for doc in self.documents:
            if self._matches(doc, query):
                matched.append(dict(doc))
        return InMemoryCursor(matched)

    @staticmethod
    def _matches(doc: Dict[str, Any], query: Dict[str, Any]) -> bool:
        for key, expected in query.items():
            actual = doc.get(key)
            if isinstance(expected, dict):
                if "$gte" in expected and actual < expected["$gte"]:
                    return False
                if "$lte" in expected and actual > expected["$lte"]:
                    return False
            elif actual != expected:
                return False
        return True

    def aggregate(self, pipeline: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        counts: Dict[str, int] = {}
        for doc in self.documents:
            op = doc["operation_name"]
            counts[op] = counts.get(op, 0) + 1
        rows = [{"operation_name": op, "count": cnt} for op, cnt in counts.items()]
        rows.sort(key=lambda r: (-r["count"], r["operation_name"]))
        return rows


class InMemoryRoleDAO(IRoleDAO):
    """In-memory Role + RoleSkillRequirement DAO for unit tests."""

    def __init__(self) -> None:
        self.roles: Dict[int, Role] = {}
        self.requirements: Dict[int, RoleSkillRequirement] = {}
        self._role_seq = 1
        self._req_seq = 1
        self.skill_dao: Optional[InMemorySkillDAO] = None

    def create(self, role: Role, cursor: Any = None) -> Role:
        created = Role(
            role_name=role.role_name,
            description=role.description,
            role_id=self._role_seq,
            created_at=datetime.now(timezone.utc),
        )
        self.roles[self._role_seq] = created
        self._role_seq += 1
        return created

    def get_by_id(self, role_id: int) -> Optional[Role]:
        return self.roles.get(role_id)

    def get_by_name(self, role_name: str) -> Optional[Role]:
        target = role_name.strip().lower()
        return next((r for r in self.roles.values() if r.role_name.lower() == target), None)

    def get_all(self) -> List[Role]:
        return sorted(self.roles.values(), key=lambda r: r.role_name)

    def update(self, role: Role, cursor: Any = None) -> Role:
        assert role.role_id is not None
        self.roles[role.role_id] = role
        return role

    def get_skill_requirement(
        self, role_id: int, skill_id: int
    ) -> Optional[RoleSkillRequirement]:
        return next(
            (
                r
                for r in self.requirements.values()
                if r.role_id == role_id and r.skill_id == skill_id
            ),
            None,
        )

    def add_skill_requirement(
        self, requirement: RoleSkillRequirement, cursor: Any = None
    ) -> RoleSkillRequirement:
        created = RoleSkillRequirement(
            role_id=requirement.role_id,
            skill_id=requirement.skill_id,
            required_level=requirement.required_level,
            requirement_id=self._req_seq,
        )
        self.requirements[self._req_seq] = created
        self._req_seq += 1
        return created

    def update_skill_requirement(
        self, requirement: RoleSkillRequirement, cursor: Any = None
    ) -> RoleSkillRequirement:
        assert requirement.requirement_id is not None
        self.requirements[requirement.requirement_id] = requirement
        return requirement

    def get_role_skill_requirements(self, role_id: int) -> List[Dict[str, Any]]:
        assert self.skill_dao is not None
        role = self.roles[role_id]
        rows: List[Dict[str, Any]] = []
        for req in self.requirements.values():
            if req.role_id == role_id:
                skill = self.skill_dao.skills[req.skill_id]
                rows.append(
                    {
                        "requirement_id": req.requirement_id,
                        "role_id": role_id,
                        "role_name": role.role_name,
                        "skill_id": skill.skill_id,
                        "skill_name": skill.skill_name,
                        "category": skill.category,
                        "required_level": req.required_level,
                    }
                )
        return sorted(rows, key=lambda r: r["skill_name"])

    def get_most_required_skills_report(self) -> List[Dict[str, Any]]:
        assert self.skill_dao is not None
        grouped: Dict[int, List[int]] = {}
        for req in self.requirements.values():
            grouped.setdefault(req.skill_id, []).append(req.required_level)

        rows: List[Dict[str, Any]] = []
        for skill_id, levels in grouped.items():
            skill = self.skill_dao.skills[skill_id]
            rows.append(
                {
                    "skill_id": skill_id,
                    "skill_name": skill.skill_name,
                    "category": skill.category,
                    "roles_requiring_skill": len(levels),
                    "avg_required_proficiency": round(sum(levels) / len(levels), 2),
                }
            )
        rows.sort(
            key=lambda r: (
                -r["roles_requiring_skill"],
                -r["avg_required_proficiency"],
                r["skill_name"],
            )
        )
        rank = 0
        prev_key = None
        for row in rows:
            key = (row["roles_requiring_skill"], row["avg_required_proficiency"])
            if key != prev_key:
                rank += 1
                prev_key = key
            row["skill_rank"] = rank
        return rows


class InMemorySkillDAO(ISkillDAO):
    """In-memory Skill DAO for unit tests."""

    def __init__(self) -> None:
        self.skills: Dict[int, Skill] = {}
        self._seq = 1

    def create(self, skill: Skill, cursor: Any = None) -> Skill:
        created = Skill(
            skill_name=skill.skill_name,
            category=skill.category,
            description=skill.description,
            skill_id=self._seq,
            created_at=datetime.now(timezone.utc),
        )
        self.skills[self._seq] = created
        self._seq += 1
        return created

    def get_by_id(self, skill_id: int) -> Optional[Skill]:
        return self.skills.get(skill_id)

    def get_by_name(self, skill_name: str) -> Optional[Skill]:
        target = skill_name.strip().lower()
        return next((s for s in self.skills.values() if s.skill_name.lower() == target), None)

    def get_all(self) -> List[Skill]:
        return sorted(self.skills.values(), key=lambda s: s.skill_name)

    def update(self, skill: Skill, cursor: Any = None) -> Skill:
        assert skill.skill_id is not None
        self.skills[skill.skill_id] = skill
        return skill


class InMemoryEmployeeDAO(IEmployeeDAO):
    """In-memory Employee + EmployeeSkill DAO for unit tests."""

    def __init__(self, role_dao: InMemoryRoleDAO, skill_dao: InMemorySkillDAO) -> None:
        self._role_dao = role_dao
        self._skill_dao = skill_dao
        self.employees: Dict[int, Employee] = {}
        self.employee_skills: Dict[Tuple[int, int], EmployeeSkill] = {}
        self.pending_requests: Dict[int, Dict[str, Any]] = {}
        self._emp_seq = 1
        self._es_seq = 1
        self._req_seq = 1

    def create(self, employee: Employee, cursor: Any = None) -> Employee:
        created = Employee(
            employee_code=employee.employee_code,
            full_name=employee.full_name,
            email=employee.email,
            password_hash=employee.password_hash,
            role_id=employee.role_id,
            user_role=employee.user_role,
            manager_id=employee.manager_id,
            is_active=employee.is_active,
            employee_id=self._emp_seq,
            created_at=datetime.now(timezone.utc),
        )
        self.employees[self._emp_seq] = created
        self._emp_seq += 1
        return created

    def get_by_id(self, employee_id: int) -> Optional[Employee]:
        return self.employees.get(employee_id)

    def get_by_code(self, employee_code: str) -> Optional[Employee]:
        code = employee_code.strip().upper()
        return next((e for e in self.employees.values() if e.employee_code == code), None)

    def get_by_email(self, email: str) -> Optional[Employee]:
        target = email.strip().lower()
        return next((e for e in self.employees.values() if e.email == target), None)

    def get_all(self) -> List[Employee]:
        return sorted(self.employees.values(), key=lambda e: e.employee_code)

    def get_by_manager(self, manager_id: int) -> List[Employee]:
        return sorted(
            [e for e in self.employees.values() if e.manager_id == manager_id],
            key=lambda e: e.employee_code,
        )

    def get_profile_details(self, employee_id: int) -> Optional[Dict[str, Any]]:
        emp = self.employees.get(employee_id)
        if emp is None:
            return None
        role = self._role_dao.get_by_id(emp.role_id)
        mgr = self.employees.get(emp.manager_id) if emp.manager_id else None
        return {
            "employee_id": emp.employee_id,
            "employee_code": emp.employee_code,
            "full_name": emp.full_name,
            "email": emp.email,
            "user_role": emp.user_role,
            "role_id": emp.role_id,
            "role_name": role.role_name if role else "",
            "manager_id": emp.manager_id,
            "manager_code": mgr.employee_code if mgr else None,
            "manager_name": mgr.full_name if mgr else None,
            "is_active": emp.is_active,
            "created_at": emp.created_at,
        }

    def update(self, employee: Employee, cursor: Any = None) -> Employee:
        assert employee.employee_id is not None
        self.employees[employee.employee_id] = employee
        return employee

    def get_employee_skills(self, employee_id: int) -> List[Dict[str, Any]]:
        rows: List[Dict[str, Any]] = []
        for (eid, sid), es in self.employee_skills.items():
            if eid == employee_id:
                skill = self._skill_dao.skills[sid]
                rows.append(
                    {
                        "employee_skill_id": es.employee_skill_id,
                        "employee_id": eid,
                        "skill_id": sid,
                        "skill_name": skill.skill_name,
                        "category": skill.category,
                        "current_level": es.current_level,
                        "last_updated": es.last_updated,
                    }
                )
        return sorted(rows, key=lambda r: r["skill_name"])

    def get_employee_skill(
        self, employee_id: int, skill_id: int, cursor: Any = None
    ) -> Optional[EmployeeSkill]:
        return self.employee_skills.get((employee_id, skill_id))

    def upsert_employee_skill(
        self, employee_skill: EmployeeSkill, cursor: Any = None
    ) -> EmployeeSkill:
        key = (employee_skill.employee_id, employee_skill.skill_id)
        existing = self.employee_skills.get(key)
        now = datetime.now(timezone.utc)
        if existing is None:
            saved = EmployeeSkill(
                employee_id=employee_skill.employee_id,
                skill_id=employee_skill.skill_id,
                current_level=employee_skill.current_level,
                employee_skill_id=self._es_seq,
                last_updated=now,
            )
            self._es_seq += 1
        else:
            saved = EmployeeSkill(
                employee_id=employee_skill.employee_id,
                skill_id=employee_skill.skill_id,
                current_level=employee_skill.current_level,
                employee_skill_id=existing.employee_skill_id,
                last_updated=now,
            )
        self.employee_skills[key] = saved
        return saved

    def create_pending_request(
        self, employee: Employee, requested_by: str, cursor: Any = None
    ) -> Dict[str, Any]:
        req = {
            "request_id": self._req_seq,
            "employee_code": employee.employee_code,
            "full_name": employee.full_name,
            "email": employee.email,
            "password_hash": employee.password_hash,
            "user_role": employee.user_role,
            "role_id": employee.role_id,
            "manager_id": employee.manager_id,
            "status": "PENDING",
            "requested_by": requested_by,
            "reviewed_by": None,
            "requested_at": datetime.now(timezone.utc),
            "reviewed_at": None,
        }
        self.pending_requests[self._req_seq] = req
        self._req_seq += 1
        return dict(req)

    def get_pending_request_by_id(
        self, request_id: int, cursor: Any = None
    ) -> Optional[Dict[str, Any]]:
        req = self.pending_requests.get(request_id)
        return dict(req) if req else None

    def get_pending_requests(self, status: str = "PENDING") -> List[Dict[str, Any]]:
        rows = []
        for req in self.pending_requests.values():
            if req["status"] == status:
                role = self._role_dao.get_by_id(req["role_id"])
                row = dict(req)
                row["role_name"] = role.role_name if role else ""
                rows.append(row)
        return rows

    def has_pending_code_or_email(self, employee_code: str, email: str) -> bool:
        code = employee_code.strip().upper()
        target_email = email.strip().lower()
        return any(
            req["status"] == "PENDING"
            and (req["employee_code"] == code or req["email"] == target_email)
            for req in self.pending_requests.values()
        )

    def update_pending_request_status(
        self, request_id: int, status: str, reviewer_id: int, cursor: Any = None
    ) -> Dict[str, Any]:
        req = self.pending_requests[request_id]
        req["status"] = status
        req["reviewed_by"] = reviewer_id
        req["reviewed_at"] = datetime.now(timezone.utc)
        return dict(req)


class InMemoryCourseDAO(ICourseDAO):
    """In-memory Course + CourseSkill DAO for unit tests."""

    def __init__(self, skill_dao: InMemorySkillDAO) -> None:
        self._skill_dao = skill_dao
        self.enrolment_dao: Optional[InMemoryEnrolmentDAO] = None
        self.courses: Dict[int, Course] = {}
        self.course_skills: Dict[Tuple[int, int], CourseSkill] = {}
        self._course_seq = 1
        self._cs_seq = 1

    def create(self, course: Course, cursor: Any = None) -> Course:
        created = Course(
            course_code=course.course_code,
            title=course.title,
            capacity=course.capacity,
            description=course.description,
            is_active=course.is_active,
            course_id=self._course_seq,
            created_at=datetime.now(timezone.utc),
        )
        self.courses[self._course_seq] = created
        self._course_seq += 1
        return created

    def get_by_id(
        self, course_id: int, cursor: Any = None, lock_for_update: bool = False
    ) -> Optional[Course]:
        return self.courses.get(course_id)

    def get_by_code(self, course_code: str) -> Optional[Course]:
        code = course_code.strip().upper()
        return next((c for c in self.courses.values() if c.course_code == code), None)

    def get_all(self, active_only: bool = False) -> List[Course]:
        items = [c for c in self.courses.values() if not active_only or c.is_active]
        return sorted(items, key=lambda c: c.course_code)

    def update(self, course: Course, cursor: Any = None) -> Course:
        assert course.course_id is not None
        self.courses[course.course_id] = course
        return course

    def get_course_skill(self, course_id: int, skill_id: int) -> Optional[CourseSkill]:
        return self.course_skills.get((course_id, skill_id))

    def add_course_skill(
        self, course_skill: CourseSkill, cursor: Any = None
    ) -> CourseSkill:
        created = CourseSkill(
            course_id=course_skill.course_id,
            skill_id=course_skill.skill_id,
            course_skill_id=self._cs_seq,
        )
        self._cs_seq += 1
        self.course_skills[(course_skill.course_id, course_skill.skill_id)] = created
        return created

    def get_course_skills(
        self, course_id: int, cursor: Any = None
    ) -> List[Dict[str, Any]]:
        rows: List[Dict[str, Any]] = []
        for (cid, sid), cs in self.course_skills.items():
            if cid == course_id:
                skill = self._skill_dao.skills[sid]
                rows.append(
                    {
                        "course_skill_id": cs.course_skill_id,
                        "course_id": cid,
                        "skill_id": sid,
                        "skill_name": skill.skill_name,
                        "category": skill.category,
                    }
                )
        return sorted(rows, key=lambda r: r["skill_name"])

    def get_courses_for_skill_ids(self, skill_ids: List[int]) -> List[Dict[str, Any]]:
        if not skill_ids:
            return []
        target = set(skill_ids)
        rows: List[Dict[str, Any]] = []
        for (cid, sid) in self.course_skills:
            if sid in target:
                course = self.courses[cid]
                if not course.is_active:
                    continue
                avail = self.get_course_availability(cid)
                rows.append(
                    {
                        "course_id": cid,
                        "course_code": course.course_code,
                        "title": course.title,
                        "capacity": course.capacity,
                        "available_seats": avail["available_seats"] if avail else course.capacity,
                        "skill_id": sid,
                        "skill_name": self._skill_dao.skills[sid].skill_name,
                    }
                )
        return sorted(rows, key=lambda r: (-r["available_seats"], r["course_code"]))

    def get_course_availability(self, course_id: int) -> Optional[Dict[str, Any]]:
        course = self.courses.get(course_id)
        if course is None:
            return None
        enrs = (
            [e for e in self.enrolment_dao.enrolments.values() if e.course_id == course_id]
            if self.enrolment_dao
            else []
        )
        active = sum(1 for e in enrs if e.status == STATUS_ENROLLED)
        waitlisted = sum(1 for e in enrs if e.status == STATUS_WAITLISTED)
        completed = sum(1 for e in enrs if e.status == STATUS_COMPLETED)
        dropped = sum(1 for e in enrs if e.status == STATUS_DROPPED)
        return {
            "course_id": course_id,
            "course_code": course.course_code,
            "title": course.title,
            "capacity": course.capacity,
            "is_active": course.is_active,
            "total_enrolments": len(enrs),
            "active_enrolments": active,
            "waitlisted_enrolments": waitlisted,
            "completed_enrolments": completed,
            "dropped_enrolments": dropped,
            "available_seats": course.capacity - active,
        }

    def get_course_completion_report(self) -> List[Dict[str, Any]]:
        rows: List[Dict[str, Any]] = []
        for cid, course in self.courses.items():
            avail = self.get_course_availability(cid)
            assert avail is not None
            total = avail["total_enrolments"]
            completed = avail["completed_enrolments"]
            pct = round((completed * 100.0) / total, 2) if total > 0 else 0.0
            rows.append(
                {
                    "course_id": cid,
                    "course_code": course.course_code,
                    "course_name": course.title,
                    "capacity": course.capacity,
                    "total_enrolments": total,
                    "completed_enrolments": completed,
                    "active_enrolments": avail["active_enrolments"],
                    "waitlisted_enrolments": avail["waitlisted_enrolments"],
                    "available_seats": avail["available_seats"],
                    "completion_percentage": pct,
                }
            )
        return sorted(rows, key=lambda r: (-r["completion_percentage"], r["course_code"]))


class InMemoryEnrolmentDAO(IEnrolmentDAO):
    """In-memory Enrolment DAO supporting FIFO waitlist ordering."""

    def __init__(self, employee_dao: InMemoryEmployeeDAO, course_dao: InMemoryCourseDAO) -> None:
        self._employee_dao = employee_dao
        self._course_dao = course_dao
        self.enrolments: Dict[int, Enrolment] = {}
        self._seq = 1
        self._clock = datetime(2026, 12, 1, 9, 0, 0, tzinfo=timezone.utc)

    def create(self, enrolment: Enrolment, cursor: Any = None) -> Enrolment:
        self._clock += timedelta(minutes=1)
        created = Enrolment(
            employee_id=enrolment.employee_id,
            course_id=enrolment.course_id,
            status=enrolment.status,
            enrolment_id=self._seq,
            enrolled_at=self._clock,
            completed_at=None,
            updated_at=self._clock,
        )
        self.enrolments[self._seq] = created
        self._seq += 1
        return created

    def get_by_id(self, enrolment_id: int, cursor: Any = None) -> Optional[Enrolment]:
        return self.enrolments.get(enrolment_id)

    def get_by_employee_and_course(
        self, employee_id: int, course_id: int, cursor: Any = None
    ) -> Optional[Enrolment]:
        return next(
            (
                e
                for e in self.enrolments.values()
                if e.employee_id == employee_id and e.course_id == course_id
            ),
            None,
        )

    def get_by_employee(self, employee_id: int) -> List[Dict[str, Any]]:
        rows: List[Dict[str, Any]] = []
        for e in self.enrolments.values():
            if e.employee_id == employee_id:
                c = self._course_dao.courses[e.course_id]
                rows.append(
                    {
                        "enrolment_id": e.enrolment_id,
                        "employee_id": e.employee_id,
                        "course_id": e.course_id,
                        "course_code": c.course_code,
                        "course_title": c.title,
                        "status": e.status,
                        "enrolled_at": e.enrolled_at,
                        "completed_at": e.completed_at,
                        "updated_at": e.updated_at,
                    }
                )
        return sorted(rows, key=lambda r: r["enrolled_at"], reverse=True)

    def get_by_course(self, course_id: int) -> List[Dict[str, Any]]:
        rows: List[Dict[str, Any]] = []
        for e in self.enrolments.values():
            if e.course_id == course_id:
                emp = self._employee_dao.employees[e.employee_id]
                rows.append(
                    {
                        "enrolment_id": e.enrolment_id,
                        "employee_id": e.employee_id,
                        "employee_code": emp.employee_code,
                        "employee_name": emp.full_name,
                        "course_id": e.course_id,
                        "status": e.status,
                        "enrolled_at": e.enrolled_at,
                        "completed_at": e.completed_at,
                    }
                )
        return rows

    def get_waitlisted_by_course(
        self, course_id: Optional[int] = None, cursor: Any = None
    ) -> List[Dict[str, Any]]:
        filtered = [
            e
            for e in self.enrolments.values()
            if e.status == STATUS_WAITLISTED
            and (course_id is None or e.course_id == course_id)
        ]
        filtered.sort(key=lambda e: (e.enrolled_at, e.enrolment_id))
        positions: Dict[int, int] = {}
        rows: List[Dict[str, Any]] = []
        for e in filtered:
            pos = positions.get(e.course_id, 0) + 1
            positions[e.course_id] = pos
            emp = self._employee_dao.employees[e.employee_id]
            c = self._course_dao.courses[e.course_id]
            rows.append(
                {
                    "enrolment_id": e.enrolment_id,
                    "course_id": e.course_id,
                    "course_code": c.course_code,
                    "course_title": c.title,
                    "employee_id": e.employee_id,
                    "employee_code": emp.employee_code,
                    "employee_name": emp.full_name,
                    "enrolled_at": e.enrolled_at,
                    "waitlist_position": pos,
                }
            )
        return rows

    def get_earliest_waitlisted(
        self, course_id: int, cursor: Any = None
    ) -> Optional[Enrolment]:
        candidates = [
            e
            for e in self.enrolments.values()
            if e.course_id == course_id and e.status == STATUS_WAITLISTED
        ]
        if not candidates:
            return None
        candidates.sort(key=lambda e: (e.enrolled_at, e.enrolment_id))
        return candidates[0]

    def count_active_enrolled(
        self, course_id: int, cursor: Any = None, lock_for_update: bool = False
    ) -> int:
        return sum(
            1
            for e in self.enrolments.values()
            if e.course_id == course_id and e.status == STATUS_ENROLLED
        )

    def update_status(
        self,
        enrolment_id: int,
        new_status: str,
        completed_at: Optional[datetime] = None,
        cursor: Any = None,
    ) -> Enrolment:
        existing = self.enrolments[enrolment_id]
        updated = Enrolment(
            employee_id=existing.employee_id,
            course_id=existing.course_id,
            status=new_status,
            enrolment_id=existing.enrolment_id,
            enrolled_at=existing.enrolled_at,
            completed_at=completed_at,
            updated_at=datetime.now(timezone.utc),
        )
        self.enrolments[enrolment_id] = updated
        return updated

    def get_team_learning_progress(self, manager_id: int) -> List[Dict[str, Any]]:
        rows: List[Dict[str, Any]] = []
        for emp in self._employee_dao.get_by_manager(manager_id):
            emp_enrs = [
                e for e in self.enrolments.values() if e.employee_id == emp.employee_id
            ]
            if not emp_enrs:
                rows.append(
                    {
                        "employee_id": emp.employee_id,
                        "employee_code": emp.employee_code,
                        "employee_name": emp.full_name,
                        "course_code": None,
                        "course_title": None,
                        "status": "NOT_ENROLLED",
                        "enrolled_at": None,
                        "completed_at": None,
                    }
                )
            else:
                for e in emp_enrs:
                    c = self._course_dao.courses[e.course_id]
                    rows.append(
                        {
                            "employee_id": emp.employee_id,
                            "employee_code": emp.employee_code,
                            "employee_name": emp.full_name,
                            "course_code": c.course_code,
                            "course_title": c.title,
                            "status": e.status,
                            "enrolled_at": e.enrolled_at,
                            "completed_at": e.completed_at,
                        }
                    )
        return rows


@pytest.fixture
def platform_env() -> Dict[str, Any]:
    """Build a fresh, seeded in-memory platform stack for repeatable tests."""
    role_dao = InMemoryRoleDAO()
    skill_dao = InMemorySkillDAO()
    role_dao.skill_dao = skill_dao
    emp_dao = InMemoryEmployeeDAO(role_dao, skill_dao)
    course_dao = InMemoryCourseDAO(skill_dao)
    enr_dao = InMemoryEnrolmentDAO(emp_dao, course_dao)
    course_dao.enrolment_dao = enr_dao

    mongo_col = InMemoryMongoCollection()
    activity_logger = ActivityLogger(collection=mongo_col)  # type: ignore[arg-type]
    audit_service = ActivityLogService(activity_logger)
    tx_manager = FakeTransactionManager()

    emp_service = EmployeeService(emp_dao, role_dao, skill_dao, audit_service, tx_manager)
    role_service = RoleService(role_dao, skill_dao, audit_service)
    skill_service = SkillService(skill_dao, audit_service)
    skill_gap_service = SkillGapService(emp_dao, role_dao, course_dao, audit_service)
    course_service = CourseService(course_dao, skill_dao, enr_dao, audit_service)
    enrolment_service = EnrolmentService(
        tx_manager, enr_dao, course_dao, emp_dao, audit_service  # type: ignore[arg-type]
    )
    report_service = ReportService(emp_dao, role_dao, course_dao, skill_gap_service)

    # Seed roles
    r_junior = role_dao.create(Role("Junior Python Developer"))
    r_backend = role_dao.create(Role("Backend Python Engineer"))
    r_admin = role_dao.create(Role("L&D Specialist"))

    # Seed skills
    s_python = skill_dao.create(Skill("Python Programming", "Programming"))
    s_sql = skill_dao.create(Skill("SQL Server & T-SQL", "Database"))
    s_pytest = skill_dao.create(Skill("Unit Testing with pytest", "QA"))

    # Seed role requirements
    assert r_junior.role_id and r_backend.role_id
    assert s_python.skill_id and s_sql.skill_id and s_pytest.skill_id
    role_dao.add_skill_requirement(RoleSkillRequirement(r_junior.role_id, s_python.skill_id, 3))
    role_dao.add_skill_requirement(RoleSkillRequirement(r_junior.role_id, s_sql.skill_id, 2))
    role_dao.add_skill_requirement(RoleSkillRequirement(r_backend.role_id, s_python.skill_id, 4))
    role_dao.add_skill_requirement(RoleSkillRequirement(r_backend.role_id, s_sql.skill_id, 4))
    role_dao.add_skill_requirement(RoleSkillRequirement(r_backend.role_id, s_pytest.skill_id, 4))

    # Seed users (admin, manager, 2 employees)
    pw_hash = hash_password("Learn@123")
    admin = emp_dao.create(
        Employee("EMP-101", "Admin User", "admin@test.local", pw_hash, r_admin.role_id, ROLE_LD_ADMIN)
    )
    manager = emp_dao.create(
        Employee("EMP-102", "Manager User", "mgr@test.local", pw_hash, r_backend.role_id, ROLE_MANAGER)
    )
    emp1 = emp_dao.create(
        Employee("EMP-104", "Rohan Verma", "rohan@test.local", pw_hash, r_junior.role_id, ROLE_EMPLOYEE, manager_id=manager.employee_id)
    )
    emp2 = emp_dao.create(
        Employee("EMP-105", "Meera Iyer", "meera@test.local", pw_hash, r_backend.role_id, ROLE_EMPLOYEE, manager_id=manager.employee_id)
    )

    # Seed baseline skills: Rohan has Python=3, SQL=2 (exceeds Junior? exact match; vs Backend has gaps 1,2,4=7)
    assert emp1.employee_id is not None
    emp_dao.upsert_employee_skill(EmployeeSkill(emp1.employee_id, s_python.skill_id, 3))
    emp_dao.upsert_employee_skill(EmployeeSkill(emp1.employee_id, s_sql.skill_id, 2))

    # Seed courses (Course 1 capacity=1 to easily test waitlist; Course 2 capacity=2)
    c1 = course_dao.create(Course("CRS-101", "Python Mastery", capacity=1))
    c2 = course_dao.create(Course("CRS-102", "SQL & pytest Bootcamp", capacity=2))
    assert c1.course_id and c2.course_id
    course_dao.add_course_skill(CourseSkill(c1.course_id, s_python.skill_id))
    course_dao.add_course_skill(CourseSkill(c2.course_id, s_sql.skill_id))
    course_dao.add_course_skill(CourseSkill(c2.course_id, s_pytest.skill_id))

    return {
        "admin": admin,
        "manager": manager,
        "emp1": emp1,
        "emp2": emp2,
        "roles": {"junior": r_junior, "backend": r_backend, "admin": r_admin},
        "skills": {"python": s_python, "sql": s_sql, "pytest": s_pytest},
        "courses": {"c1": c1, "c2": c2},
        "services": {
            "employee": emp_service,
            "role": role_service,
            "skill": skill_service,
            "skill_gap": skill_gap_service,
            "course": course_service,
            "enrolment": enrolment_service,
            "report": report_service,
            "audit": audit_service,
        },
        "daos": {
            "employee": emp_dao,
            "role": role_dao,
            "skill": skill_dao,
            "course": course_dao,
            "enrolment": enr_dao,
        },
        "mongo_col": mongo_col,
    }
