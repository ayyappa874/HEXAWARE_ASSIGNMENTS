"""Tests for the local stdlib HTTP web dashboard API."""

import json
import threading
import urllib.error
import urllib.request

from web import create_web_server


def _req(url: str, method: str = "GET", payload=None, token: str = ""):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        return err.code, json.loads(err.read().decode("utf-8"))


def test_web_api_auth_overview_reports_and_rbac(app_ctx):
    server = create_web_server(app_ctx["context"], host="127.0.0.1", port=0)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{port}"
    try:
        status, body = _req(f"{base}/api/health")
        assert status == 200 and body["status"] == "healthy"

        # Protected endpoint rejects unauthenticated call
        status, _ = _req(f"{base}/api/overview")
        assert status == 403

        # Admin login succeeds
        status, login = _req(f"{base}/api/auth/login", "POST", {"identifier": "ADM-001", "password": "Admin@123"})
        assert status == 200
        admin_token = login["token"]

        status, overview = _req(f"{base}/api/overview", token=admin_token)
        assert status == 200 and overview["total_farmers"] == 1

        status, reports = _req(f"{base}/api/reports", token=admin_token)
        assert status == 200 and len(reports["r1_farmer_sales"]) == 1

        # Buyer login blocked from admin audit endpoint
        status, buyer_login = _req(f"{base}/api/auth/login", "POST", {"identifier": "BUY-001", "password": "Buyer@123"})
        assert status == 200
        status, _ = _req(f"{base}/api/audit", token=buyer_login["token"])
        assert status == 403
    finally:
        server.shutdown()
        server.server_close()
