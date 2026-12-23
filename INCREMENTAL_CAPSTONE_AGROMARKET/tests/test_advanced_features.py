"""Tests for AI-FEFO allocation, spoilage alerts, tamper-evident audit hash-chaining, ML models, and QR SVG."""

from datetime import date, timedelta

from app.ai.demand_service import get_demand_model_card, optimize_dynamic_price, predict_7d_demand
from app.ai.freshness_service import get_model_card, predict_freshness
from entity.harvest_batch import HarvestBatch
from entity.inventory import Inventory
from web import create_web_server


def test_freshness_model_v2_monotonic_decay_and_card():
    card = get_model_card()
    assert card is not None
    assert card["dataset_rows"] >= 1000
    assert card["metrics"]["test_r2"] >= 0.85

    fresh_days = predict_freshness("Tomato", 1, 6.0, 85.0, 9.0)
    older_days = predict_freshness("Tomato", 12, 6.0, 85.0, 9.0)
    abused_days = predict_freshness("Tomato", 12, 28.0, 45.0, 5.0)
    assert fresh_days > older_days >= abused_days >= 0.0


def test_demand_model_and_dynamic_pricing():
    card = get_demand_model_card()
    assert card is not None
    assert card["dataset_rows"] >= 500
    assert card["metrics"]["test_r2"] >= 0.85

    low_price_d = predict_7d_demand("Tomato", 30.0, 40.0, avg_freshness_score=8.0)
    high_price_d = predict_7d_demand("Tomato", 52.0, 40.0, avg_freshness_score=8.0)
    assert low_price_d > high_price_d

    clearance = optimize_dynamic_price("Tomato", 40.0, remaining_shelf_life_days=1.0, available_stock_kg=50.0)
    assert clearance["urgency"] == "CLEARANCE"
    assert clearance["recommended_price"] < 40.0


def test_audit_hash_chain_detects_tampering(app_ctx):
    ctx = app_ctx["context"]
    col = app_ctx["mongo_col"]

    ctx.activity_log_service.record("OP_ONE", "REC-1", "ADM-001", {"step": 1})
    ctx.activity_log_service.record("OP_TWO", "REC-2", "ADM-001", {"step": 2})

    clean = ctx.activity_log_service.verify_integrity()
    assert clean["valid"] is True
    assert clean["checked_entries"] == 2

    # Tamper directly with first document's payload
    col.docs[0]["details"]["step"] = 999
    tampered = ctx.activity_log_service.verify_integrity()
    assert tampered["valid"] is False
    assert tampered["tampered_record_id"] == "REC-1"


def test_fefo_allocation_prioritizes_shortest_shelf_life(app_ctx):
    ctx = app_ctx["context"]
    farmer_user = app_ctx["farmer_user"]
    produce_id = app_ctx["produce"].produce_id

    # Create an older tomato batch that should be picked BEFORE batch #1
    urgent_batch = ctx.batch_service.create_batch(
        farmer_user,
        produce_id,
        date.today() - timedelta(days=5),
        10.0,
        storage_temperature=18.0,
        humidity=60.0,
        initial_quality=5.0,
    )
    # Give custom predictor where older batch has 1.5d remaining vs 7.5d for batch #1
    ctx.intelligence_service._predictor_fn = lambda p, age, t, h, q: 1.5 if age >= 5 else 7.5

    plan = ctx.intelligence_service.recommend_fefo_allocation(farmer_user, "Tomato", 15.0, 40.0)
    assert plan["fully_fulfilled"] is True
    assert plan["allocations"][0]["batch_id"] == urgent_batch.batch_id
    assert plan["allocations"][0]["allocated_qty"] == 10.0
    assert plan["allocations"][1]["allocated_qty"] == 5.0
    assert plan["projected_waste_prevented_inr"] == 400.0


def test_qr_svg_endpoint_returns_valid_svg(app_ctx):
    import threading
    import urllib.request

    server = create_web_server(app_ctx["context"], host="127.0.0.1", port=0)
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/trace/1/qr", timeout=5) as resp:
            body = resp.read().decode("utf-8")
            assert resp.status == 200
            assert "<svg" in body
    finally:
        server.shutdown()
        server.server_close()
