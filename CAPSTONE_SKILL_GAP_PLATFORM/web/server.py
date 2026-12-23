"""HTTP JSON API and static dashboard server wired to the platform Service layer."""

from datetime import date, datetime
from decimal import Decimal
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets
import threading
from typing import Any, Dict, Optional, Tuple
from urllib.parse import parse_qs, urlparse

from entity.course import Course
from entity.employee import Employee
from entity.role import Role
from entity.skill import Skill
from exception import (
    AuthorizationException,
    BusinessRuleException,
    CourseFullException,
    DuplicateEnrolmentException,
    InvalidSkillLevelException,
    NotFoundException,
    SkillGapPlatformError,
    ValidationException,
)
from main.menu import ApplicationContext

STATIC_DIR = Path(__file__).resolve().parent / "static"

_MIME_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
}


def _json_default(obj: Any) -> Any:
    """Serialize datetime, Decimal, and Entity objects safely (never exposing secrets)."""
    if isinstance(obj, (datetime, date)):
        return obj.isoformat()
    if isinstance(obj, Decimal):
        return float(obj)
    if isinstance(obj, Employee):
        return {
            "employee_id": obj.employee_id,
            "employee_code": obj.employee_code,
            "full_name": obj.full_name,
            "email": obj.email,
            "user_role": obj.user_role,
            "role_id": obj.role_id,
            "manager_id": obj.manager_id,
            "is_active": obj.is_active,
        }
    if isinstance(obj, Role):
        return {
            "role_id": obj.role_id,
            "role_name": obj.role_name,
            "description": obj.description,
        }
    if isinstance(obj, Skill):
        return {
            "skill_id": obj.skill_id,
            "skill_name": obj.skill_name,
            "category": obj.category,
            "description": obj.description,
        }
    if isinstance(obj, Course):
        return {
            "course_id": obj.course_id,
            "course_code": obj.course_code,
            "title": obj.title,
            "description": obj.description,
            "capacity": obj.capacity,
            "is_active": obj.is_active,
        }
    if hasattr(obj, "__dict__"):
        return {
            k.lstrip("_"): v
            for k, v in obj.__dict__.items()
            if "password" not in k.lower()
        }
    return str(obj)


class SessionStore:
    """Thread-safe in-memory session token store for local web authentication."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._sessions: Dict[str, int] = {}

    def create_session(self, employee_id: int) -> str:
        token = secrets.token_urlsafe(32)
        with self._lock:
            self._sessions[token] = employee_id
        return token

    def get_employee_id(self, token: Optional[str]) -> Optional[int]:
        if not token:
            return None
        with self._lock:
            return self._sessions.get(token)

    def revoke_session(self, token: Optional[str]) -> None:
        if not token:
            return
        with self._lock:
            self._sessions.pop(token, None)


class SkillGapHTTPHandler(BaseHTTPRequestHandler):
    """Serves the visual dashboard and REST-style JSON endpoints."""

    ctx: ApplicationContext
    sessions: SessionStore

    def log_message(self, format: str, *args: Any) -> None:
        """Keep console output concise."""
        return

    def _send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload, default=_json_default).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_static(self, rel_path: str) -> None:
        safe_name = "index.html" if rel_path in ("", "/") else rel_path.lstrip("/")
        target = (STATIC_DIR / safe_name).resolve()
        if not str(target).startswith(str(STATIC_DIR.resolve())) or not target.is_file():
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "File not found."})
            return
        content = target.read_bytes()
        mime = _MIME_TYPES.get(target.suffix.lower(), "application/octet-stream")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _read_json_body(self) -> Dict[str, Any]:
        length_raw = self.headers.get("Content-Length", "0")
        try:
            length = int(length_raw)
        except ValueError as exc:
            raise ValidationException("Invalid Content-Length header.") from exc
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValidationException("Invalid JSON request body.") from exc
        if not isinstance(data, dict):
            raise ValidationException("JSON body must be an object.")
        return data

    def _get_token(self) -> Optional[str]:
        auth_header = self.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            return auth_header[7:].strip()
        return self.headers.get("X-Session-Token")

    def _require_authenticated_user(self) -> Employee:
        emp_id = self.sessions.get_employee_id(self._get_token())
        if emp_id is None:
            raise AuthorizationException("Please sign in to continue.")
        employees = self.ctx.employee_service._employee_dao  # internal lookup by id
        user = employees.get_by_id(emp_id)
        if user is None or not user.is_active:
            raise AuthorizationException("Session expired or account inactive.")
        return user

    @staticmethod
    def _parse_int(value: Any, field: str) -> int:
        if isinstance(value, bool):
            raise ValidationException(f"{field} must be an integer.")
        try:
            return int(value)
        except (TypeError, ValueError) as exc:
            raise ValidationException(f"{field} must be a valid integer.") from exc

    def _handle_error(self, exc: Exception) -> None:
        if isinstance(exc, AuthorizationException):
            self._send_json(HTTPStatus.FORBIDDEN, {"error": exc.message, "code": exc.error_code})
        elif isinstance(exc, NotFoundException):
            self._send_json(HTTPStatus.NOT_FOUND, {"error": exc.message, "code": exc.error_code})
        elif isinstance(exc, (DuplicateEnrolmentException, CourseFullException)):
            self._send_json(HTTPStatus.CONFLICT, {"error": exc.message, "code": exc.error_code})
        elif isinstance(exc, (InvalidSkillLevelException, ValidationException, BusinessRuleException)):
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": exc.message, "code": exc.error_code})
        elif isinstance(exc, SkillGapPlatformError):
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": exc.message, "code": exc.error_code})
        else:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": "Unexpected server error."})

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)

        if not path.startswith("/api/"):
            self._send_static(path)
            return

        try:
            if path == "/api/health":
                self._send_json(HTTPStatus.OK, {"status": "ok"})
                return

            if path == "/api/public/roles":
                roles = self.ctx.role_service.list_roles()
                self._send_json(HTTPStatus.OK, {"roles": roles})
                return

            user = self._require_authenticated_user()

            if path == "/api/auth/me":
                assert user.employee_id is not None
                profile = self.ctx.employee_service.get_employee_details(user, user.employee_id)
                self._send_json(HTTPStatus.OK, {"user": user, "profile": profile})
            elif path == "/api/roles":
                self._send_json(HTTPStatus.OK, {"roles": self.ctx.role_service.list_roles()})
            elif path == "/api/skills":
                self._send_json(HTTPStatus.OK, {"skills": self.ctx.skill_service.list_skills()})
            elif path == "/api/employees":
                emps = self.ctx.employee_service.list_accessible_employees(user)
                self._send_json(HTTPStatus.OK, {"employees": emps})
            elif path == "/api/employees/skills":
                emp_id = (
                    self._parse_int(query["employee_id"][0], "employee_id")
                    if "employee_id" in query
                    else user.employee_id
                )
                assert emp_id is not None
                skills = self.ctx.employee_service.get_employee_skills(user, emp_id)
                self._send_json(HTTPStatus.OK, {"skills": skills})
            elif path == "/api/employees/pending":
                pending = self.ctx.employee_service.list_pending_employee_requests(user)
                self._send_json(HTTPStatus.OK, {"pending": pending})
            elif path == "/api/skill-gap":
                emp_id = (
                    self._parse_int(query["employee_id"][0], "employee_id")
                    if "employee_id" in query
                    else user.employee_id
                )
                target_role_id = (
                    self._parse_int(query["target_role_id"][0], "target_role_id")
                    if "target_role_id" in query and query["target_role_id"][0]
                    else None
                )
                assert emp_id is not None
                report = self.ctx.skill_gap_service.calculate_skill_gap(
                    user, emp_id, target_role_id=target_role_id
                )
                self._send_json(HTTPStatus.OK, {"report": report})
            elif path == "/api/courses":
                courses = self.ctx.course_service.list_courses()
                enriched = []
                for course in courses:
                    assert course.course_id is not None
                    details = self.ctx.course_service.get_course_details(course.course_id)
                    enriched.append(details)
                self._send_json(HTTPStatus.OK, {"courses": enriched})
            elif path == "/api/enrolments/my":
                assert user.employee_id is not None
                rows = self.ctx.enrolment_service.get_employee_enrolments(user, user.employee_id)
                self._send_json(HTTPStatus.OK, {"enrolments": rows})
            elif path == "/api/enrolments/employee":
                emp_id = self._parse_int(query.get("employee_id", [None])[0], "employee_id")
                rows = self.ctx.enrolment_service.get_employee_enrolments(user, emp_id)
                self._send_json(HTTPStatus.OK, {"enrolments": rows})
            elif path == "/api/enrolments/waitlists":
                cid = (
                    self._parse_int(query["course_id"][0], "course_id")
                    if "course_id" in query and query["course_id"][0]
                    else None
                )
                rows = self.ctx.enrolment_service.get_waitlists(user, course_id=cid)
                self._send_json(HTTPStatus.OK, {"waitlists": rows})
            elif path == "/api/enrolments/active":
                # Helper view for L&D Admin to complete/drop any active enrolment
                from util.constants import ROLE_LD_ADMIN
                from util.security import require_role

                require_role(user, [ROLE_LD_ADMIN])
                courses = self.ctx.course_service.list_courses()
                all_rows = []
                for c in courses:
                    assert c.course_id is not None
                    for row in self.ctx.enrolment_service._enrolment_dao.get_by_course(c.course_id):
                        row["course_code"] = c.course_code
                        row["course_title"] = c.title
                        all_rows.append(row)
                self._send_json(HTTPStatus.OK, {"enrolments": all_rows})
            elif path == "/api/team/progress":
                rows = self.ctx.enrolment_service.get_team_learning_progress(user)
                self._send_json(HTTPStatus.OK, {"progress": rows})
            elif path == "/api/reports/r1":
                emp_id = (
                    self._parse_int(query["employee_id"][0], "employee_id")
                    if "employee_id" in query and query["employee_id"][0]
                    else None
                )
                rows = self.ctx.report_service.generate_r1_skill_gap_report(user, employee_id=emp_id)
                self._send_json(HTTPStatus.OK, {"rows": rows})
            elif path == "/api/reports/r2":
                rows = self.ctx.report_service.generate_r2_course_completion_report(user)
                self._send_json(HTTPStatus.OK, {"rows": rows})
            elif path == "/api/reports/r3":
                rows = self.ctx.report_service.generate_r3_most_required_skills_report(user)
                self._send_json(HTTPStatus.OK, {"rows": rows})
            elif path == "/api/audit/logs":
                record_id = query.get("record_id", [""])[0].strip()
                op_name = query.get("operation_name", [""])[0].strip()
                actor_code = query.get("performed_by", [""])[0].strip()
                if record_id:
                    docs = self.ctx.activity_log_service.search_by_record_id(user, record_id)
                elif op_name or actor_code:
                    docs = self.ctx.activity_log_service.filter_by_operation(
                        user,
                        operation_name=op_name or None,
                        performed_by=actor_code or None,
                    )
                else:
                    docs = self.ctx.activity_log_service.get_recent_activity(user, limit=30)
                counts = self.ctx.activity_log_service.get_operation_counts(user)
                self._send_json(HTTPStatus.OK, {"logs": docs, "counts": counts})
            else:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unknown endpoint '{path}'."})
        except Exception as exc:
            self._handle_error(exc)

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        if not path.startswith("/api/"):
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found."})
            return

        try:
            body = self._read_json_body()

            if path == "/api/auth/login":
                identifier = str(body.get("identifier", ""))
                password = str(body.get("password", ""))
                user = self.ctx.employee_service.authenticate(identifier, password)
                assert user.employee_id is not None
                token = self.sessions.create_session(user.employee_id)
                profile = self.ctx.employee_service.get_employee_details(user, user.employee_id)
                self._send_json(
                    HTTPStatus.OK,
                    {"token": token, "user": user, "profile": profile},
                )
                return

            if path == "/api/auth/logout":
                self.sessions.revoke_session(self._get_token())
                self._send_json(HTTPStatus.OK, {"status": "logged_out"})
                return

            if path == "/api/employees/request":
                token_emp_id = self.sessions.get_employee_id(self._get_token())
                requester = "SELF"
                if token_emp_id is not None:
                    req_user = self.ctx.employee_service._employee_dao.get_by_id(token_emp_id)
                    if req_user is not None:
                        requester = req_user.employee_code
                mgr_raw = body.get("manager_id")
                mgr_id = self._parse_int(mgr_raw, "manager_id") if mgr_raw not in (None, "") else None
                req = self.ctx.employee_service.submit_employee_request(
                    employee_code=str(body.get("employee_code", "")),
                    full_name=str(body.get("full_name", "")),
                    email=str(body.get("email", "")),
                    plain_password=str(body.get("password", "")),
                    role_id=self._parse_int(body.get("role_id"), "role_id"),
                    manager_id=mgr_id,
                    requested_by=requester,
                )
                self._send_json(HTTPStatus.CREATED, {"request": req})
                return

            user = self._require_authenticated_user()

            if path == "/api/employees/approve":
                req_id = self._parse_int(body.get("request_id"), "request_id")
                created = self.ctx.employee_service.approve_employee_request(user, req_id)
                self._send_json(HTTPStatus.OK, {"employee": created})
            elif path == "/api/employees/reject":
                req_id = self._parse_int(body.get("request_id"), "request_id")
                rejected = self.ctx.employee_service.reject_employee_request(user, req_id)
                self._send_json(HTTPStatus.OK, {"request": rejected})
            elif path == "/api/employees/skills":
                saved = self.ctx.employee_service.add_employee_skill(
                    user,
                    self._parse_int(body.get("employee_id"), "employee_id"),
                    self._parse_int(body.get("skill_id"), "skill_id"),
                    self._parse_int(body.get("level"), "level"),
                )
                self._send_json(HTTPStatus.CREATED, {"employee_skill": saved})
            elif path == "/api/roles":
                role = self.ctx.role_service.create_role(
                    user,
                    str(body.get("role_name", "")),
                    body.get("description"),
                )
                self._send_json(HTTPStatus.CREATED, {"role": role})
            elif path == "/api/roles/requirements":
                req = self.ctx.role_service.add_role_skill_requirement(
                    user,
                    self._parse_int(body.get("role_id"), "role_id"),
                    self._parse_int(body.get("skill_id"), "skill_id"),
                    self._parse_int(body.get("required_level"), "required_level"),
                )
                self._send_json(HTTPStatus.CREATED, {"requirement": req})
            elif path == "/api/skills":
                skill = self.ctx.skill_service.create_skill(
                    user,
                    str(body.get("skill_name", "")),
                    str(body.get("category", "")),
                    body.get("description"),
                )
                self._send_json(HTTPStatus.CREATED, {"skill": skill})
            elif path == "/api/courses":
                course = self.ctx.course_service.create_course(
                    user,
                    str(body.get("course_code", "")),
                    str(body.get("title", "")),
                    self._parse_int(body.get("capacity"), "capacity"),
                    body.get("description"),
                )
                self._send_json(HTTPStatus.CREATED, {"course": course})
            elif path == "/api/courses/skills":
                mapping = self.ctx.course_service.map_course_skill(
                    user,
                    self._parse_int(body.get("course_id"), "course_id"),
                    self._parse_int(body.get("skill_id"), "skill_id"),
                )
                self._send_json(HTTPStatus.CREATED, {"course_skill": mapping})
            elif path == "/api/enrolments/enrol":
                emp_id = (
                    self._parse_int(body["employee_id"], "employee_id")
                    if body.get("employee_id") not in (None, "")
                    else user.employee_id
                )
                assert emp_id is not None
                enr = self.ctx.enrolment_service.enrol_employee(
                    user, emp_id, self._parse_int(body.get("course_id"), "course_id")
                )
                self._send_json(HTTPStatus.CREATED, {"enrolment": enr})
            elif path == "/api/enrolments/drop":
                res = self.ctx.enrolment_service.drop_enrolment(
                    user, self._parse_int(body.get("enrolment_id"), "enrolment_id")
                )
                self._send_json(HTTPStatus.OK, res)
            elif path == "/api/enrolments/promote":
                promoted = self.ctx.enrolment_service.promote_waitlisted_employee(
                    user, self._parse_int(body.get("course_id"), "course_id")
                )
                self._send_json(HTTPStatus.OK, {"promoted": promoted})
            elif path == "/api/enrolments/complete":
                res = self.ctx.enrolment_service.complete_course(
                    user, self._parse_int(body.get("enrolment_id"), "enrolment_id")
                )
                self._send_json(HTTPStatus.OK, res)
            else:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unknown endpoint '{path}'."})
        except Exception as exc:
            self._handle_error(exc)


def create_web_server(
    ctx: ApplicationContext,
    host: str = "127.0.0.1",
    port: int = 8000,
) -> ThreadingHTTPServer:
    """Create a configured ThreadingHTTPServer sharing the injected ApplicationContext."""
    session_store = SessionStore()

    class BoundHandler(SkillGapHTTPHandler):
        pass

    BoundHandler.ctx = ctx
    BoundHandler.sessions = session_store
    return ThreadingHTTPServer((host, port), BoundHandler)
