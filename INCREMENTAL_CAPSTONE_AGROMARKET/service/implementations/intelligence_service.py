"""AI-FEFO smart batch allocation & event-driven spoilage/low-stock alert service."""

from datetime import date
from typing import Any, Callable, Dict, List, Optional

from dao.interfaces.dao_interfaces import (
    IHarvestBatchDAO,
    IInventoryDAO,
    IProduceDAO,
    IReportDAO,
)
from entity.app_user import AppUser
from exception.domain_exceptions import ValidationException
from logging_service.activity_log_service import ActivityLogService
from util.constants import SUPPORTED_PRODUCE_TYPES
from util.validators import validate_positive_float


class IntelligenceService:
    """Provides AI-FEFO allocation, spoilage alerts, and waste-reduction KPIs."""

    def __init__(
        self,
        batch_dao: IHarvestBatchDAO,
        inventory_dao: IInventoryDAO,
        produce_dao: IProduceDAO,
        report_dao: IReportDAO,
        activity_log_service: ActivityLogService,
        predictor_fn: Optional[Callable[[str, int, float, float, float], float]] = None,
    ) -> None:
        self._batch_dao = batch_dao
        self._inventory_dao = inventory_dao
        self._produce_dao = produce_dao
        self._report_dao = report_dao
        self._audit = activity_log_service
        self._predictor_fn = predictor_fn

    def _predict_days(self, ptype: str, age: int, temp: float, hum: float, qual: float) -> float:
        if self._predictor_fn is not None:
            return float(self._predictor_fn(ptype, age, temp, hum, qual))
        from app.ai.freshness_service import predict_freshness
        return float(predict_freshness(ptype, age, temp, hum, qual))

    @staticmethod
    def _infer_type(produce_name: str) -> Optional[str]:
        low = produce_name.lower()
        return next((t for t in SUPPORTED_PRODUCE_TYPES if t.lower() in low), None)

    def recommend_fefo_allocation(
        self,
        actor: AppUser,
        produce_keyword: str,
        requested_qty: float,
        estimated_unit_price: float = 40.0,
        skip_expired: bool = True,
    ) -> Dict[str, Any]:
        """Allocate requested quantity using AI First-Expired-First-Out ordering."""
        qty_needed = validate_positive_float(requested_qty, "requested_qty")
        key = (produce_keyword or "").strip().lower()
        if not key:
            raise ValidationException("Produce keyword is required for FEFO allocation.")

        inventories = {inv.batch_id: inv for inv in self._inventory_dao.get_all()}
        candidates: List[Dict[str, Any]] = []

        for batch in self._batch_dao.get_all():
            pname = (batch.produce_name or "").lower()
            if key not in pname:
                continue
            inv = inventories.get(batch.batch_id or -1)
            avail = inv.available_quantity if inv else 0.0
            if avail <= 0:
                continue

            age_days = max(0, (date.today() - batch.harvest_date).days)
            ptype = self._infer_type(batch.produce_name or "")
            predicted_days: Optional[float] = None
            if (
                ptype
                and batch.storage_temperature is not None
                and batch.humidity is not None
                and batch.initial_quality is not None
            ):
                predicted_days = round(
                    max(0.0, self._predict_days(ptype, age_days, batch.storage_temperature, batch.humidity, batch.initial_quality)),
                    2,
                )

            expiry_days = (
                (batch.expected_expiry_date - date.today()).days
                if batch.expected_expiry_date is not None
                else None
            )
            effective_days = predicted_days if predicted_days is not None else float(expiry_days if expiry_days is not None else 999)
            if skip_expired and effective_days <= 0:
                continue

            candidates.append({
                "batch_id": batch.batch_id,
                "produce_name": batch.produce_name,
                "available_quantity": avail,
                "harvest_age_days": age_days,
                "predicted_remaining_days": predicted_days,
                "calendar_days_to_expiry": expiry_days,
                "effective_days_left": effective_days,
            })

        # Sort shortest remaining shelf life first (FEFO)
        candidates.sort(key=lambda c: (c["effective_days_left"], c["batch_id"] or 0))

        allocations: List[Dict[str, Any]] = []
        remaining = qty_needed
        at_risk_saved_kg = 0.0

        for cand in candidates:
            if remaining <= 0:
                break
            take = round(min(remaining, cand["available_quantity"]), 2)
            remaining = round(remaining - take, 2)
            if cand["effective_days_left"] <= 5.0:
                at_risk_saved_kg = round(at_risk_saved_kg + take, 2)
            allocations.append({
                "batch_id": cand["batch_id"],
                "produce_name": cand["produce_name"],
                "allocated_qty": take,
                "remaining_after": round(cand["available_quantity"] - take, 2),
                "predicted_remaining_days": cand["predicted_remaining_days"],
                "urgency": "HIGH" if cand["effective_days_left"] <= 2.0 else ("MEDIUM" if cand["effective_days_left"] <= 5.0 else "NORMAL"),
            })

        fulfilled_qty = round(qty_needed - remaining, 2)
        spoilage_value_saved = round(at_risk_saved_kg * estimated_unit_price, 2)

        self._audit.record(
            "FEFO_ALLOCATION_COMPUTED",
            f"FEFO-{produce_keyword.upper()}",
            actor.user_code,
            {
                "requested_qty": qty_needed,
                "fulfilled_qty": fulfilled_qty,
                "batches_used": len(allocations),
                "spoilage_value_saved_inr": spoilage_value_saved,
            },
        )

        return {
            "produce_query": produce_keyword,
            "requested_qty": qty_needed,
            "fulfilled_qty": fulfilled_qty,
            "shortfall_qty": remaining,
            "fully_fulfilled": remaining == 0,
            "allocations": allocations,
            "at_risk_stock_prioritized_kg": at_risk_saved_kg,
            "projected_waste_prevented_inr": spoilage_value_saved,
        }

    def get_operational_alerts(self, low_stock_threshold: float = 20.0) -> Dict[str, Any]:
        """Generate real-time spoilage risk and low-stock operational alerts."""
        alerts: List[Dict[str, Any]] = []
        r2_rows = self._report_dao.get_r2_batch_inventory_risk()
        potential_loss_inr = 0.0

        for row in r2_rows:
            avail = float(row.get("available_quantity") or 0)
            days_left = row.get("days_to_expiry")
            risk = str(row.get("risk_level") or "LOW")

            if risk == "HIGH" and avail > 0:
                est_value = round(avail * 40.0, 2)
                potential_loss_inr += est_value
                alerts.append({
                    "severity": "CRITICAL",
                    "type": "EXPIRY_RISK",
                    "batch_id": row["batch_id"],
                    "produce_name": row["produce_name"],
                    "message": (
                        f"Batch #{row['batch_id']} ({row['produce_name']}) has {avail:.1f} units "
                        f"at HIGH expiry risk (days left: {days_left}). Apply 25% clearance markdown."
                    ),
                    "recommended_action": "APPLY_CLEARANCE_MARKDOWN_25PCT",
                    "estimated_value_at_risk_inr": est_value,
                })
            elif risk == "MEDIUM" and avail > 0:
                alerts.append({
                    "severity": "WARNING",
                    "type": "EXPIRY_SOON",
                    "batch_id": row["batch_id"],
                    "produce_name": row["produce_name"],
                    "message": (
                        f"Batch #{row['batch_id']} ({row['produce_name']}) expires in {days_left} days "
                        f"({avail:.1f} units remaining). Prioritize in FEFO dispatch."
                    ),
                    "recommended_action": "PRIORITIZE_FEFO_DISPATCH",
                    "estimated_value_at_risk_inr": round(avail * 40.0, 2),
                })

            if 0 < avail <= low_stock_threshold:
                alerts.append({
                    "severity": "INFO",
                    "type": "LOW_STOCK",
                    "batch_id": row["batch_id"],
                    "produce_name": row["produce_name"],
                    "message": f"Batch #{row['batch_id']} ({row['produce_name']}) is running low ({avail:.1f} units left).",
                    "recommended_action": "NOTIFY_FARMER_RESTOCK",
                    "estimated_value_at_risk_inr": 0.0,
                })

        return {
            "total_alerts": len(alerts),
            "critical_count": sum(1 for a in alerts if a["severity"] == "CRITICAL"),
            "warning_count": sum(1 for a in alerts if a["severity"] == "WARNING"),
            "projected_value_at_risk_inr": round(potential_loss_inr, 2),
            "alerts": alerts,
        }
