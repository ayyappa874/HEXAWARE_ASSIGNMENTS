"""Standard-library HTTP JSON API + static asset server for AgroMarket Intelligence."""

import json
import secrets
from datetime import date, datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, Optional, Tuple
from urllib.parse import parse_qs, urlparse

from entity.app_user import AppUser
from exception.base_exception import AgroMarketPlatformError
from exception.domain_exceptions import (
    AuthorizationException,
    BusinessRuleException,
    NotFoundException,
    ValidationException,
)
from main.context import ApplicationContext
from util.constants import ROLE_BUYER, ROLE_FARMER, ROLE_MARKET_ADMIN

STATIC_DIR = Path(__file__).resolve().parent / "static"


def _json_default(obj: Any) -> Any:
    if isinstance(obj, (datetime, date)):
        return obj.isoformat()
    if hasattr(obj, "to_safe_dict"):
        return obj.to_safe_dict()
    if hasattr(obj, "to_dict"):
        return obj.to_dict()
    return str(obj)


def _error_status(exc: AgroMarketPlatformError) -> HTTPStatus:
    if isinstance(exc, AuthorizationException):
        return HTTPStatus.FORBIDDEN if exc.error_code == "AUTHORIZATION_ERROR" else HTTPStatus.UNAUTHORIZED
    if isinstance(exc, NotFoundException):
        return HTTPStatus.NOT_FOUND
    if isinstance(exc, ValidationException):
        return HTTPStatus.BAD_REQUEST
    if isinstance(exc, BusinessRuleException):
        return HTTPStatus.CONFLICT
    return HTTPStatus.INTERNAL_SERVER_ERROR


def create_web_server(
    context: ApplicationContext,
    host: str = "127.0.0.1",
    port: int = 8000,
) -> ThreadingHTTPServer:
    """Create a threaded HTTP server serving the web dashboard and JSON API."""
    sessions: Dict[str, int] = {}

    class AgroMarketHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            return

        def _send_json(self, status: HTTPStatus, payload: Any) -> None:
            body = json.dumps(payload, default=_json_default).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _send_static(self, filename: str, content_type: str) -> None:
            target = (STATIC_DIR / filename).resolve()
            if not target.exists() or STATIC_DIR.resolve() not in target.parents:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Static asset not found"})
                return
            data = target.read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _read_json(self) -> Dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0") or 0)
            if length == 0:
                return {}
            raw = self.rfile.read(length)
            try:
                data = json.loads(raw.decode("utf-8"))
                return data if isinstance(data, dict) else {}
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ValidationException(f"Invalid JSON request body: {exc}") from exc

        def _get_current_user(self) -> AppUser:
            auth = self.headers.get("Authorization", "")
            token = auth.replace("Bearer ", "", 1).strip() if auth.startswith("Bearer ") else ""
            if not token or token not in sessions:
                raise AuthorizationException("Authentication required. Please sign in.")
            user_id = sessions[token]
            user = context.auth_service.get_user_by_id(user_id)
            if user is None:
                sessions.pop(token, None)
                raise AuthorizationException("Session expired. Please sign in again.")
            return user

        def _parse_path(self) -> Tuple[str, Dict[str, str]]:
            parsed = urlparse(self.path)
            qs = {k: v[0] for k, v in parse_qs(parsed.query).items() if v}
            return parsed.path.rstrip("/") or "/", qs

        def do_GET(self) -> None:
            path, qs = self._parse_path()
            if path in {"/", "/index.html"}:
                return self._send_static("index.html", "text/html; charset=utf-8")
            if path == "/styles.css":
                return self._send_static("styles.css", "text/css; charset=utf-8")
            if path == "/app.js":
                return self._send_static("app.js", "application/javascript; charset=utf-8")
            if path == "/api/health":
                return self._send_json(HTTPStatus.OK, {"status": "healthy", "service": "AgroMarket Intelligence"})

            if path.startswith("/trace/") and path.endswith("/qr"):
                import io
                import segno
                batch_id = int(path.split("/")[2])
                qr = segno.make(f"http://{host}:{port}/trace/{batch_id}")
                buf = io.BytesIO()
                qr.save(buf, kind="svg", scale=5, border=2)
                data = buf.getvalue()
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "image/svg+xml")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return

            if path.startswith("/trace/") and len(path.split("/")) == 3:
                try:
                    batch_id = int(path.split("/")[2])
                    batch = context.batch_service.get_batch(batch_id)
                    events = context.traceability_service.list_events(batch_id=batch_id)
                    items_html = "".join(
                        f"<li><strong>{e.event_type}</strong> — {e.location or '-'} ({e.event_description or ''})</li>"
                        for e in events
                    ) or "<li>No events yet.</li>"
                    html = (
                        f"<!DOCTYPE html><html><head><meta charset='utf-8'/><title>Batch #{batch_id} Passport</title>"
                        "<style>body{font-family:Segoe UI,sans-serif;background:#f3f7f4;padding:24px;color:#0f2018}"
                        ".card{max-width:620px;margin:auto;background:#fff;padding:24px;border-radius:14px;box-shadow:0 8px 28px rgba(0,0,0,.1)}</style></head>"
                        f"<body><div class='card'><h1>Batch #{batch_id} Traceability Passport</h1>"
                        f"<p><strong>Produce:</strong> {batch.produce_name}<br/>"
                        f"<strong>Harvested:</strong> {batch.harvest_date} | <strong>Qty:</strong> {batch.quantity}<br/>"
                        f"<strong>Storage:</strong> {batch.storage_temperature}°C / {batch.humidity}% RH | <strong>Quality:</strong> {batch.initial_quality}/10</p>"
                        f"<h3>Timeline</h3><ul>{items_html}</ul>"
                        f"<div style='text-align:center'><img src='/trace/{batch_id}/qr' width='140' alt='QR'/></div></div></body></html>"
                    ).encode("utf-8")
                    self.send_response(HTTPStatus.OK)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(html)))
                    self.end_headers()
                    self.wfile.write(html)
                    return
                except AgroMarketPlatformError as exc:
                    return self._send_json(_error_status(exc), {"error": str(exc)})

            try:
                user = self._get_current_user()
                if path == "/api/me":
                    return self._send_json(HTTPStatus.OK, {"user": user.to_safe_dict()})
                if path == "/api/overview":
                    farmers = context.farmer_service.list_farmers()
                    buyers = context.buyer_service.list_buyers()
                    produce = context.produce_service.list_produce()
                    batches = context.batch_service.list_batches()
                    inventory = context.inventory_service.list_inventory()
                    orders = context.order_service.list_orders()
                    total_rev = sum(o.total_amount for o in orders if o.order_status != "Cancelled")
                    total_avail = sum(i.available_quantity for i in inventory)
                    return self._send_json(HTTPStatus.OK, {
                        "total_farmers": len(farmers),
                        "total_buyers": len(buyers),
                        "total_produce": len(produce),
                        "total_batches": len(batches),
                        "total_orders": len(orders),
                        "total_revenue": round(total_rev, 2),
                        "available_stock": round(total_avail, 2),
                    })
                if path == "/api/farmers":
                    return self._send_json(HTTPStatus.OK, {"farmers": [f.to_dict() for f in context.farmer_service.list_farmers()]})
                if path == "/api/buyers":
                    return self._send_json(HTTPStatus.OK, {"buyers": [b.to_dict() for b in context.buyer_service.list_buyers()]})
                if path == "/api/produce":
                    fid = user.linked_farmer_id if user.user_role == ROLE_FARMER and qs.get("mine") == "1" else None
                    return self._send_json(HTTPStatus.OK, {"produce": [p.to_dict() for p in context.produce_service.list_produce(farmer_id=fid)]})
                if path == "/api/batches":
                    fid = user.linked_farmer_id if user.user_role == ROLE_FARMER and qs.get("mine") == "1" else None
                    return self._send_json(HTTPStatus.OK, {"batches": [b.to_dict() for b in context.batch_service.list_batches(farmer_id=fid)]})
                if path == "/api/inventory":
                    return self._send_json(HTTPStatus.OK, {"inventory": [i.to_dict() for i in context.inventory_service.list_inventory()]})
                if path == "/api/orders":
                    bid = user.linked_buyer_id if user.user_role == ROLE_BUYER else None
                    return self._send_json(HTTPStatus.OK, {"orders": [o.to_dict() for o in context.order_service.list_orders(buyer_id=bid)]})
                if path.startswith("/api/orders/") and path.endswith("/items"):
                    oid = int(path.split("/")[3])
                    return self._send_json(HTTPStatus.OK, {"items": [it.to_dict() for it in context.order_service.get_order_items(oid)]})
                if path == "/api/deliveries":
                    return self._send_json(HTTPStatus.OK, {"deliveries": [d.to_dict() for d in context.delivery_service.list_deliveries()]})
                if path == "/api/traceability":
                    bid = int(qs["batch_id"]) if "batch_id" in qs else None
                    return self._send_json(HTTPStatus.OK, {"events": [e.to_dict() for e in context.traceability_service.list_events(batch_id=bid)]})
                if path == "/api/prices":
                    return self._send_json(HTTPStatus.OK, {"recommendations": [r.to_dict() for r in context.freshness_service.list_price_recommendations()]})
                if path.startswith("/api/freshness/batch/"):
                    bid = int(path.split("/")[-1])
                    return self._send_json(HTTPStatus.OK, context.freshness_service.predict_batch(user, bid))
                if path == "/api/admin/pending-users":
                    return self._send_json(HTTPStatus.OK, {"users": [u.to_safe_dict() for u in context.auth_service.list_pending_users(user)]})
                if path == "/api/reports":
                    return self._send_json(HTTPStatus.OK, {
                        "r1_farmer_sales": context.report_service.get_r1_farmer_sales(),
                        "r2_inventory_risk": context.report_service.get_r2_batch_inventory_risk(),
                        "r3_produce_demand": context.report_service.get_r3_top_produce_demand(),
                    })
                if path == "/api/audit":
                    if user.user_role != ROLE_MARKET_ADMIN:
                        raise AuthorizationException("Only MARKET_ADMIN can view audit logs.")
                    record_id = qs.get("record_id") or None
                    return self._send_json(HTTPStatus.OK, {
                        "logs": context.activity_log_service.search(record_id=record_id, limit=50),
                        "counts": context.activity_log_service.get_operation_counts(),
                    })
                if path == "/api/audit/verify":
                    if user.user_role != ROLE_MARKET_ADMIN:
                        raise AuthorizationException("Only MARKET_ADMIN can verify audit integrity.")
                    return self._send_json(HTTPStatus.OK, context.activity_log_service.verify_integrity())
                if path == "/api/alerts":
                    return self._send_json(HTTPStatus.OK, context.intelligence_service.get_operational_alerts())
                if path == "/api/model/metrics":
                    from app.ai.demand_service import get_demand_model_card
                    from app.ai.freshness_service import get_model_card
                    return self._send_json(HTTPStatus.OK, {
                        "freshness_model": get_model_card(),
                        "demand_model": get_demand_model_card(),
                    })
                return self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unknown endpoint: {path}"})
            except AgroMarketPlatformError as exc:
                return self._send_json(_error_status(exc), {"error": str(exc), "code": exc.error_code})
            except ValueError as exc:
                return self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})

        def do_POST(self) -> None:
            path, _ = self._parse_path()
            try:
                body = self._read_json()

                if path == "/api/auth/login":
                    user = context.auth_service.authenticate(
                        str(body.get("identifier", "")),
                        str(body.get("password", "")),
                    )
                    token = secrets.token_urlsafe(24)
                    assert user.user_id is not None
                    sessions[token] = user.user_id
                    return self._send_json(HTTPStatus.OK, {"token": token, "user": user.to_safe_dict()})

                if path == "/api/auth/register":
                    created = context.auth_service.request_registration(
                        user_code=str(body.get("user_code", "")),
                        full_name=str(body.get("full_name", "")),
                        email=str(body.get("email", "")),
                        plain_password=str(body.get("password", "")),
                        requested_role=str(body.get("user_role", "BUYER")),
                    )
                    return self._send_json(HTTPStatus.CREATED, {"user": created.to_safe_dict()})

                if path == "/api/auth/logout":
                    auth = self.headers.get("Authorization", "")
                    token = auth.replace("Bearer ", "", 1).strip() if auth.startswith("Bearer ") else ""
                    sessions.pop(token, None)
                    return self._send_json(HTTPStatus.OK, {"message": "Signed out"})

                user = self._get_current_user()

                if path == "/api/freshness/predict":
                    res = context.freshness_service.predict_manual(
                        user,
                        produce_type=str(body.get("produce_type", "")),
                        harvest_age_days=int(body.get("harvest_age_days", 0)),
                        storage_temperature=float(body.get("storage_temperature", 0)),
                        humidity=float(body.get("humidity", 0)),
                        initial_quality=float(body.get("initial_quality", 0)),
                    )
                    return self._send_json(HTTPStatus.OK, res)

                if path == "/api/prices/recommend":
                    rec = context.freshness_service.generate_price_recommendation(
                        user,
                        produce_id=int(body["produce_id"]),
                        base_price=float(body["base_price"]),
                        remaining_shelf_life_days=float(body["remaining_shelf_life_days"]),
                    )
                    return self._send_json(HTTPStatus.CREATED, {"recommendation": rec.to_dict()})

                if path == "/api/produce":
                    fid = int(body.get("farmer_id") or user.linked_farmer_id or 0)
                    created = context.produce_service.add_produce(
                        user,
                        farmer_id=fid,
                        produce_name=str(body.get("produce_name", "")),
                        unit=str(body.get("unit", "kg")),
                        category=body.get("category") or None,
                        description=body.get("description") or None,
                    )
                    return self._send_json(HTTPStatus.CREATED, {"produce": created.to_dict()})

                if path == "/api/batches":
                    created = context.batch_service.create_batch(
                        user,
                        produce_id=int(body["produce_id"]),
                        harvest_date=date.fromisoformat(str(body["harvest_date"])),
                        quantity=float(body["quantity"]),
                        storage_temperature=float(body["storage_temperature"]) if body.get("storage_temperature") not in {None, ""} else None,
                        expected_expiry_date=date.fromisoformat(str(body["expected_expiry_date"])) if body.get("expected_expiry_date") else None,
                        humidity=float(body["humidity"]) if body.get("humidity") not in {None, ""} else None,
                        initial_quality=float(body["initial_quality"]) if body.get("initial_quality") not in {None, ""} else None,
                    )
                    return self._send_json(HTTPStatus.CREATED, {"batch": created.to_dict()})

                if path == "/api/orders":
                    bid = int(body.get("buyer_id") or user.linked_buyer_id or 0)
                    order = context.order_service.create_order(user, bid)
                    return self._send_json(HTTPStatus.CREATED, {"order": order.to_dict()})

                if path == "/api/orders/items":
                    item = context.order_service.add_order_item(
                        user,
                        order_id=int(body["order_id"]),
                        batch_id=int(body["batch_id"]),
                        quantity=float(body["quantity"]),
                        unit_price=float(body["unit_price"]),
                    )
                    return self._send_json(HTTPStatus.CREATED, {"item": item.to_dict()})

                if path == "/api/orders/status":
                    order = context.order_service.transition_order_status(
                        user,
                        order_id=int(body["order_id"]),
                        new_status=str(body["new_status"]),
                    )
                    return self._send_json(HTTPStatus.OK, {"order": order.to_dict()})

                if path == "/api/deliveries":
                    delivery = context.delivery_service.create_delivery(
                        user,
                        order_id=int(body["order_id"]),
                        delivery_address=str(body["delivery_address"]),
                        transport_cost=float(body["transport_cost"]) if body.get("transport_cost") not in {None, ""} else None,
                    )
                    return self._send_json(HTTPStatus.CREATED, {"delivery": delivery.to_dict()})

                if path == "/api/deliveries/status":
                    delivery = context.delivery_service.update_status(
                        user,
                        delivery_id=int(body["delivery_id"]),
                        new_status=str(body["new_status"]),
                    )
                    return self._send_json(HTTPStatus.OK, {"delivery": delivery.to_dict()})

                if path == "/api/traceability":
                    event = context.traceability_service.add_event(
                        user,
                        batch_id=int(body["batch_id"]),
                        event_type=str(body["event_type"]),
                        event_description=body.get("event_description") or None,
                        location=body.get("location") or None,
                    )
                    return self._send_json(HTTPStatus.CREATED, {"event": event.to_dict()})

                if path == "/api/admin/approve-user":
                    updated = context.auth_service.approve_user(
                        user,
                        user_id=int(body["user_id"]),
                        phone=body.get("phone") or None,
                        address=body.get("address") or None,
                    )
                    return self._send_json(HTTPStatus.OK, {"user": updated.to_safe_dict()})

                if path == "/api/admin/reject-user":
                    updated = context.auth_service.reject_user(user, user_id=int(body["user_id"]))
                    return self._send_json(HTTPStatus.OK, {"user": updated.to_safe_dict()})

                if path == "/api/fefo/allocate":
                    plan = context.intelligence_service.recommend_fefo_allocation(
                        user,
                        produce_keyword=str(body.get("produce_keyword", "")),
                        requested_qty=float(body.get("requested_qty", 0)),
                        estimated_unit_price=float(body.get("estimated_unit_price", 40.0)),
                    )
                    return self._send_json(HTTPStatus.OK, plan)

                return self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unknown endpoint: {path}"})
            except AgroMarketPlatformError as exc:
                return self._send_json(_error_status(exc), {"error": str(exc), "code": exc.error_code})
            except (KeyError, ValueError, TypeError) as exc:
                return self._send_json(HTTPStatus.BAD_REQUEST, {"error": f"Invalid request: {exc}"})

    return ThreadingHTTPServer((host, port), AgroMarketHandler)
