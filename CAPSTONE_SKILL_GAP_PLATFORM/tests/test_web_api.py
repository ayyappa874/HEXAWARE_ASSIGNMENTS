"""Unit tests for the zero-dependency web dashboard HTTP API and static files."""

import json
import threading
import urllib.error
import urllib.request
from typing import Any, Dict, Tuple

import pytest

from main.menu import ApplicationContext
from web import create_web_server


@pytest.fixture
def web_base_url(platform_env) -> str:
    """Start create_web_server on an ephemeral localhost port using in-memory services."""
    svcs = platform_env["services"]
    ctx = ApplicationContext(
        employee_service=svcs["employee"],
        role_service=svcs["role"],
        skill_service=svcs["skill"],
        skill_gap_service=svcs["skill_gap"],
        course_service=svcs["course"],
        enrolment_service=svcs["enrolment"],
        report_service=svcs["report"],
        activity_log_service=svcs["audit"],
    )
    server = create_web_server(ctx, host="127.0.0.1", port=0)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.shutdown()
        server.server_close()


def _http_json(
    url: str,
    method: str = "GET",
    body: Dict[str, Any] = None,
    token: str = "",
) -> Tuple[int, Dict[str, Any]]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode("utf-8"))


def test_web_serves_dashboard_and_blocks_unauthenticated_api(web_base_url: str) -> None:
    """Static dashboard loads (200) while protected API endpoints require auth."""
    with urllib.request.urlopen(f"{web_base_url}/", timeout=5) as resp:
        assert resp.status == 200
        html = resp.read().decode("utf-8")
        assert "Skill-Gap" in html

    status, payload = _http_json(f"{web_base_url}/api/skill-gap")
    assert status == 403
    assert "error" in payload


def test_web_login_skill_gap_enrolment_and_br2(web_base_url: str, platform_env) -> None:
    """Employee logs in via API, views skill gap, enrols, and gets 409 on duplicate."""
    status, login_res = _http_json(
        f"{web_base_url}/api/auth/login",
        method="POST",
        body={"identifier": "EMP-104", "password": "Learn@123"},
    )
    assert status == 200
    token = login_res["token"]
    assert "password_hash" not in login_res["user"]

    backend_role_id = platform_env["roles"]["backend"].role_id
    status, gap_res = _http_json(
        f"{web_base_url}/api/skill-gap?target_role_id={backend_role_id}",
        token=token,
    )
    assert status == 200
    assert gap_res["report"]["total_gap_score"] == 7

    c1_id = platform_env["courses"]["c1"].course_id
    status, enr_res = _http_json(
        f"{web_base_url}/api/enrolments/enrol",
        method="POST",
        body={"course_id": c1_id},
        token=token,
    )
    assert status == 201
    assert enr_res["enrolment"]["status"] == "ENROLLED"

    # BR2 duplicate rejection returns 409 Conflict
    status, dup_res = _http_json(
        f"{web_base_url}/api/enrolments/enrol",
        method="POST",
        body={"course_id": c1_id},
        token=token,
    )
    assert status == 409
    assert dup_res["code"] == "DUPLICATE_ENROLMENT"


def test_web_pending_employee_approval_and_admin_reports_audit(
    web_base_url: str, platform_env
) -> None:
    """Self-signup stages PENDING; Admin approves via API, views R1-R3 & MongoDB audit logs."""
    junior_role_id = platform_env["roles"]["junior"].role_id

    # 1. Submit pending request without login
    status, req_res = _http_json(
        f"{web_base_url}/api/employees/request",
        method="POST",
        body={
            "employee_code": "EMP-401",
            "full_name": "Web Applicant",
            "email": "web.applicant@test.local",
            "password": "Password@1",
            "role_id": junior_role_id,
        },
    )
    assert status == 201
    req_id = req_res["request"]["request_id"]

    # 2. Cannot log in before admin approval
    status, _ = _http_json(
        f"{web_base_url}/api/auth/login",
        method="POST",
        body={"identifier": "EMP-401", "password": "Password@1"},
    )
    assert status == 403

    # 3. Admin logs in and approves request
    status, admin_login = _http_json(
        f"{web_base_url}/api/auth/login",
        method="POST",
        body={"identifier": "EMP-101", "password": "Learn@123"},
    )
    assert status == 200
    admin_token = admin_login["token"]

    status, approve_res = _http_json(
        f"{web_base_url}/api/employees/approve",
        method="POST",
        body={"request_id": req_id},
        token=admin_token,
    )
    assert status == 200
    assert approve_res["employee"]["employee_code"] == "EMP-401"

    # 4. Now EMP-401 can log in
    status, new_login = _http_json(
        f"{web_base_url}/api/auth/login",
        method="POST",
        body={"identifier": "web.applicant@test.local", "password": "Password@1"},
    )
    assert status == 200

    # 5. Admin inspects R2, R3, and MongoDB audit logs
    status, r2 = _http_json(f"{web_base_url}/api/reports/r2", token=admin_token)
    assert status == 200 and len(r2["rows"]) == 2
    status, r3 = _http_json(f"{web_base_url}/api/reports/r3", token=admin_token)
    assert status == 200 and len(r3["rows"]) == 3
    status, audit = _http_json(f"{web_base_url}/api/audit/logs", token=admin_token)
    assert status == 200 and len(audit["counts"]) >= 1
