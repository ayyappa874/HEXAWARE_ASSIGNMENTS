"""Unit tests for RBAC, order stock reservation lifecycle, freshness AI, reports, and MongoDB audit logs."""

import pytest

from exception.domain_exceptions import (
    AuthorizationException,
    BusinessRuleException,
    InsufficientInventoryException,
)
from reports.report_formatter import (
    format_operation_counts,
    format_r1_farmer_sales,
    format_r2_inventory_risk,
    format_r3_produce_demand,
)


def test_order_reserves_and_cancels_stock_atomically(app_ctx):
    ctx = app_ctx["context"]
    buyer_user = app_ctx["buyer_user"]
    admin = app_ctx["admin"]
    batch = app_ctx["batch"]

    order = ctx.order_service.create_order(buyer_user, app_ctx["buyer"].buyer_id)
    item = ctx.order_service.add_order_item(buyer_user, order.order_id, batch.batch_id, 25.0, 40.0)
    assert item.subtotal == 1000.0

    inv = ctx.inventory_service.list_inventory()[0]
    assert inv.available_quantity == 75.0
    assert inv.reserved_quantity == 25.0

    # Cancelling releases reserved stock back to available
    ctx.order_service.transition_order_status(admin, order.order_id, "Cancelled")
    inv_after = ctx.inventory_service.list_inventory()[0]
    assert inv_after.available_quantity == 100.0
    assert inv_after.reserved_quantity == 0.0


def test_insufficient_inventory_raises(app_ctx):
    ctx = app_ctx["context"]
    buyer_user = app_ctx["buyer_user"]
    order = ctx.order_service.create_order(buyer_user, app_ctx["buyer"].buyer_id)

    with pytest.raises(InsufficientInventoryException):
        ctx.order_service.add_order_item(buyer_user, order.order_id, app_ctx["batch"].batch_id, 999.0, 40.0)


def test_invalid_order_transition_rejected(app_ctx):
    ctx = app_ctx["context"]
    buyer_user = app_ctx["buyer_user"]
    admin = app_ctx["admin"]
    order = ctx.order_service.create_order(buyer_user, app_ctx["buyer"].buyer_id)

    # Cannot jump directly from Pending to Delivered
    with pytest.raises(BusinessRuleException):
        ctx.order_service.transition_order_status(admin, order.order_id, "Delivered")


def test_rbac_blocks_buyer_from_admin_actions(app_ctx):
    ctx = app_ctx["context"]
    with pytest.raises(AuthorizationException):
        ctx.farmer_service.register_farmer(app_ctx["buyer_user"], "Unauthorized", "9111111111")


def test_pending_user_registration_and_approval(app_ctx):
    ctx = app_ctx["context"]
    pending = ctx.auth_service.request_registration("FRM-009", "Suresh Reddy", "suresh@agro.local", "Secret@1", "FARMER")
    assert pending.account_status == "PENDING"

    with pytest.raises(AuthorizationException):
        ctx.auth_service.authenticate("FRM-009", "Secret@1")

    approved = ctx.auth_service.approve_user(app_ctx["admin"], pending.user_id, phone="9888877777", address="Guntur")
    assert approved.account_status == "ACTIVE"
    assert approved.linked_farmer_id is not None

    authed = ctx.auth_service.authenticate("FRM-009", "Secret@1")
    assert authed.user_code == "FRM-009"


def test_freshness_prediction_and_dynamic_pricing(app_ctx):
    ctx = app_ctx["context"]
    pred = ctx.freshness_service.predict_batch(app_ctx["farmer_user"], app_ctx["batch"].batch_id)
    assert pred["freshness_status"] == "Fresh"
    assert pred["predicted_remaining_shelf_life_days"] == 7.5

    rec = ctx.freshness_service.generate_price_recommendation(app_ctx["farmer_user"], app_ctx["produce"].produce_id, 40.0, 7.5)
    assert rec.recommended_price > 40.0  # Fresh stock commands ML-optimized premium
    assert rec.model_version in {"demand-gbr-v1.0+freshness-v2.0", "freshness-rf-v2.0"}

    rec_low = ctx.freshness_service.generate_price_recommendation(app_ctx["farmer_user"], app_ctx["produce"].produce_id, 40.0, 1.0)
    assert rec_low.recommended_price < 40.0  # Low shelf-life triggers clearance markdown


def test_audit_logging_sanitizes_secrets_and_aggregates(app_ctx):
    ctx = app_ctx["context"]
    ctx.activity_log_service.record(
        "TEST_OP", "REC-1", "ADM-001", {"password": "secret!", "note": "safe"}
    )
    logs = ctx.activity_log_service.search(record_id="REC-1")
    assert len(logs) == 1
    assert "password" not in logs[0]["details"]
    assert logs[0]["details"]["note"] == "safe"

    counts = ctx.activity_log_service.get_operation_counts()
    assert any(c["operation_name"] == "TEST_OP" and c["count"] == 1 for c in counts)
    assert "TEST_OP" in format_operation_counts(counts)


def test_report_formatters_render_tables(app_ctx):
    ctx = app_ctx["context"]
    assert "Ravi Kumar" in format_r1_farmer_sales(ctx.report_service.get_r1_farmer_sales())
    assert "Fresh Tomato" in format_r2_inventory_risk(ctx.report_service.get_r2_batch_inventory_risk())
    assert "Fresh Tomato" in format_r3_produce_demand(ctx.report_service.get_r3_top_produce_demand())
