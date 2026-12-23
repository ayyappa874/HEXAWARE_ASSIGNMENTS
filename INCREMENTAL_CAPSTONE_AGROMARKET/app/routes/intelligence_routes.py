"""FastAPI intelligence routes: readiness, model metrics, demand optimization, and QR traceability passport."""

import io
from datetime import date
from typing import Optional

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response
from pydantic import BaseModel, Field

from app.ai.demand_service import (
    get_demand_model_card,
    is_demand_model_loaded,
    optimize_dynamic_price,
    predict_7d_demand,
)
from app.ai.freshness_classifier import classify_freshness
from app.ai.freshness_service import get_model_card, is_model_loaded, predict_freshness
from app.database.db import get_connection
from util.config import DatabaseConfig
from util.mongo_connection import MongoConnectionManager

router = APIRouter(tags=["Intelligence & Observability"])


class DynamicPriceRequest(BaseModel):
    produce_type: str = Field(min_length=2, max_length=50)
    base_price: float = Field(gt=0)
    remaining_shelf_life_days: float = Field(ge=0)
    available_stock_kg: float = Field(default=100.0, gt=0)


class DemandForecastRequest(BaseModel):
    produce_type: str = Field(min_length=2, max_length=50)
    unit_price: float = Field(gt=0)
    base_price: float = Field(gt=0)
    avg_freshness_score: float = Field(default=8.0, ge=0, le=10)
    rainfall_mm: float = Field(default=4.0, ge=0)


@router.get("/health/live")
def health_live():
    return {"status": "alive", "service": "AgroMarket Intelligence"}


@router.get("/health/ready")
def health_ready():
    checks = {"sql_server": False, "mongodb": False, "freshness_model": False, "demand_model": False}
    errors = {}

    conn = get_connection()
    if conn is not None:
        try:
            cur = conn.cursor()
            cur.execute("SELECT 1")
            cur.fetchone()
            checks["sql_server"] = True
        except Exception as exc:
            errors["sql_server"] = str(exc)
        finally:
            conn.close()
    else:
        errors["sql_server"] = "Connection returned None"

    try:
        cfg = DatabaseConfig.from_env()
        mongo = MongoConnectionManager(cfg, server_selection_timeout_ms=1500)
        mongo.get_client().admin.command("ping")
        checks["mongodb"] = True
        mongo.close()
    except Exception as exc:
        errors["mongodb"] = str(exc)

    checks["freshness_model"] = is_model_loaded()
    checks["demand_model"] = is_demand_model_loaded()

    ready = all(checks.values())
    status_code = 200 if ready else 503
    return JSONResponse(
        status_code=status_code,
        content={"status": "ready" if ready else "degraded", "checks": checks, "errors": errors},
    )


@router.get("/api/model/metrics")
def model_metrics():
    return {
        "freshness_model": get_model_card(),
        "demand_model": get_demand_model_card(),
    }


@router.post("/api/intelligence/demand-forecast")
def demand_forecast(req: DemandForecastRequest):
    demand = predict_7d_demand(
        produce_type=req.produce_type,
        unit_price=req.unit_price,
        base_price=req.base_price,
        avg_freshness_score=req.avg_freshness_score,
        rainfall_mm=req.rainfall_mm,
    )
    return {"produce_type": req.produce_type, "forecasted_7d_demand_kg": demand}


@router.post("/api/intelligence/optimize-price")
def optimize_price(req: DynamicPriceRequest):
    return optimize_dynamic_price(
        produce_type=req.produce_type,
        base_price=req.base_price,
        remaining_shelf_life_days=req.remaining_shelf_life_days,
        available_stock_kg=req.available_stock_kg,
    )


@router.get("/trace/{batch_id}/qr")
def batch_qr_svg(batch_id: int, request: Request):
    """Return a scannable SVG QR code linking to the public batch traceability passport."""
    import segno

    passport_url = str(request.base_url).rstrip("/") + f"/trace/{batch_id}"
    qr = segno.make(passport_url)
    buf = io.BytesIO()
    qr.save(buf, kind="svg", scale=5, border=2)
    return Response(content=buf.getvalue(), media_type="image/svg+xml")


@router.get("/trace/{batch_id}", response_class=HTMLResponse)
def batch_passport_html(batch_id: int, format: Optional[str] = Query(default=None)):
    """Public farm-to-fork QR Traceability Passport for a HarvestBatch (no login required)."""
    conn = get_connection()
    if conn is None:
        raise HTTPException(status_code=503, detail="Database unavailable")

    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT hb.batch_id, p.produce_name, p.category, f.farmer_name, f.address,
                   hb.harvest_date, hb.quantity, hb.storage_temperature, hb.humidity,
                   hb.initial_quality, hb.expected_expiry_date, hb.batch_status
            FROM dbo.HarvestBatch hb
            INNER JOIN dbo.Produce p ON hb.produce_id = p.produce_id
            INNER JOIN dbo.Farmer f ON p.farmer_id = f.farmer_id
            WHERE hb.batch_id = ?
            """,
            (batch_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail=f"Harvest batch {batch_id} not found")

        cur.execute(
            """
            SELECT event_type, event_description, event_timestamp, location
            FROM dbo.Traceability
            WHERE batch_id = ?
            ORDER BY event_timestamp ASC
            """,
            (batch_id,),
        )
        events = cur.fetchall()
    finally:
        conn.close()

    produce_name = row[1]
    harvest_date = row[5]
    age_days = max(0, (date.today() - harvest_date).days) if harvest_date else 0
    ai_days = None
    ai_status = "Unknown"
    for ptype in ("Tomato", "Potato", "Onion", "Apple", "Banana", "Carrot"):
        if ptype.lower() in produce_name.lower() and row[7] is not None and row[8] is not None and row[9] is not None:
            ai_days = predict_freshness(ptype, age_days, float(row[7]), float(row[8]), float(row[9]))
            ai_status = classify_freshness(ai_days)
            break

    if format == "json":
        return JSONResponse({
            "batch_id": row[0],
            "produce_name": produce_name,
            "category": row[2],
            "farmer_name": row[3],
            "origin": row[4],
            "harvest_date": harvest_date.isoformat() if harvest_date else None,
            "age_days": age_days,
            "ai_remaining_shelf_life_days": ai_days,
            "freshness_status": ai_status,
            "events": [
                {
                    "event_type": e[0],
                    "event_description": e[1],
                    "event_timestamp": e[2].isoformat() if e[2] else None,
                    "location": e[3],
                }
                for e in events
            ],
        })

    timeline_html = "".join(
        f"<li><strong>{e[0]}</strong> &mdash; {e[3] or '-'}<br/>"
        f"<small>{e[2].strftime('%Y-%m-%d %H:%M') if e[2] else '-'} | {e[1] or ''}</small></li>"
        for e in events
    ) or "<li>No traceability events recorded yet.</li>"

    badge_color = "#166534" if ai_status == "Fresh" else ("#92400e" if ai_status == "Moderate" else "#991b1b")
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Batch #{batch_id} Traceability Passport | AgroMarket</title>
  <style>
    body {{ font-family: "Segoe UI", system-ui, sans-serif; background: #f3f7f4; color: #0f2018; margin: 0; padding: 24px; }}
    .card {{ max-width: 680px; margin: auto; background: #fff; border-radius: 16px; padding: 28px; box-shadow: 0 12px 32px rgba(13,31,23,.12); }}
    .badge {{ display: inline-block; padding: 4px 12px; border-radius: 999px; background: {badge_color}; color: #fff; font-weight: 700; font-size: 12px; }}
    .grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin: 18px 0; }}
    .kv {{ background: #f8fbf9; border: 1px solid #dce6e0; border-radius: 10px; padding: 12px; }}
    .kv small {{ color: #5c7065; display: block; }}
    .qr {{ text-align: center; margin-top: 20px; }}
    ul {{ padding-left: 18px; line-height: 1.7; }}
  </style>
</head>
<body>
  <div class="card">
    <div style="display:flex;justify-content:space-between;align-items:center;">
      <h1 style="margin:0;font-size:22px;">Batch #{batch_id} Passport</h1>
      <span class="badge">AI Freshness: {ai_status}</span>
    </div>
    <p style="color:#5c7065;">Verified Farm-to-Fork Traceability &bull; AgroMarket Intelligence</p>
    <div class="grid">
      <div class="kv"><small>Produce</small><strong>{produce_name}</strong></div>
      <div class="kv"><small>Farmer &amp; Origin</small><strong>{row[3]} ({row[4] or '-'})</strong></div>
      <div class="kv"><small>Harvest Date / Age</small><strong>{harvest_date} ({age_days} days old)</strong></div>
      <div class="kv"><small>AI Shelf Life Remaining</small><strong>{f'{ai_days} days' if ai_days is not None else 'N/A'}</strong></div>
      <div class="kv"><small>Cold Storage Telemetry</small><strong>{row[7]}°C / {row[8]}% RH</strong></div>
      <div class="kv"><small>Initial Quality Score</small><strong>{row[9]} / 10</strong></div>
    </div>
    <h3>Supply Chain Timeline</h3>
    <ul>{timeline_html}</ul>
    <div class="qr">
      <img src="/trace/{batch_id}/qr" alt="Batch QR Code" width="140" />
      <p style="font-size:12px;color:#5c7065;">Scan to verify provenance live</p>
    </div>
  </div>
</body>
</html>"""
    return HTMLResponse(content=html)
