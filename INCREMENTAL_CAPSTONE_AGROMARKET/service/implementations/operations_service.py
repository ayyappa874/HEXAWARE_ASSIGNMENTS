"""Business services for Orders (SERIALIZABLE stock reservation), Deliveries, Traceability, AI Freshness, and Reports."""

from datetime import date, datetime
from typing import Any, Callable, Dict, List, Optional

from dao.interfaces.dao_interfaces import (
    IBuyerDAO,
    IDeliveryDAO,
    IHarvestBatchDAO,
    IInventoryDAO,
    IOrderDAO,
    IOrderItemDAO,
    IPriceRecommendationDAO,
    IProduceDAO,
    IReportDAO,
    ITraceabilityDAO,
)
from entity.app_user import AppUser
from entity.delivery import Delivery
from entity.order import Order, OrderItem
from entity.traceability import PriceRecommendation, TraceabilityEvent
from exception.domain_exceptions import (
    AuthorizationException,
    BusinessRuleException,
    InsufficientInventoryException,
    NotFoundException,
    ValidationException,
)
from logging_service.activity_log_service import ActivityLogService
from util.constants import (
    ALLOWED_DELIVERY_TRANSITIONS,
    ALLOWED_ORDER_TRANSITIONS,
    DELIVERY_DELIVERED,
    DELIVERY_DISPATCHED,
    DELIVERY_PENDING,
    OP_DELIVERY_CREATED,
    OP_DELIVERY_UPDATED,
    OP_FRESHNESS_PREDICTED,
    OP_ORDER_CANCELLED,
    OP_ORDER_CREATED,
    OP_ORDER_ITEM_ADDED,
    OP_ORDER_ITEM_REMOVED,
    OP_ORDER_STATUS_UPDATED,
    OP_PRICE_RECOMMENDED,
    OP_TRACE_EVENT_ADDED,
    ORDER_CANCELLED,
    ORDER_DELIVERED,
    ORDER_PENDING,
    ROLE_BUYER,
    ROLE_FARMER,
    ROLE_MARKET_ADMIN,
    SUPPORTED_PRODUCE_TYPES,
)
from util.security import require_role
from util.validators import (
    validate_humidity,
    validate_positive_float,
    validate_quality_score,
)


class OrderService:
    """Manages orders and atomic SERIALIZABLE inventory reservations."""

    def __init__(
        self,
        order_dao: IOrderDAO,
        order_item_dao: IOrderItemDAO,
        inventory_dao: IInventoryDAO,
        buyer_dao: IBuyerDAO,
        activity_log_service: ActivityLogService,
        db_manager: Optional[object] = None,
    ) -> None:
        self._order_dao = order_dao
        self._item_dao = order_item_dao
        self._inventory_dao = inventory_dao
        self._buyer_dao = buyer_dao
        self._audit = activity_log_service
        self._db_manager = db_manager

    def create_order(self, actor: AppUser, buyer_id: int) -> Order:
        require_role(actor.user_role, {ROLE_MARKET_ADMIN, ROLE_BUYER}, "create orders")
        if actor.user_role == ROLE_BUYER and actor.linked_buyer_id != buyer_id:
            raise AuthorizationException("Buyers may only create orders for their own account.")
        if self._buyer_dao.get_by_id(buyer_id) is None:
            raise NotFoundException(f"Buyer ID {buyer_id} not found.")

        created = self._order_dao.create(Order(buyer_id=buyer_id, order_status=ORDER_PENDING))
        self._audit.record(
            OP_ORDER_CREATED,
            f"ORD-{created.order_id}",
            actor.user_code,
            {"buyer_id": buyer_id, "status": created.order_status},
        )
        return created

    def list_orders(self, buyer_id: Optional[int] = None) -> List[Order]:
        if buyer_id is not None:
            return self._order_dao.get_by_buyer(buyer_id)
        return self._order_dao.get_all()

    def get_order_items(self, order_id: int) -> List[OrderItem]:
        return self._item_dao.get_by_order(order_id)

    def add_order_item(
        self, actor: AppUser, order_id: int, batch_id: int, quantity: float, unit_price: float
    ) -> OrderItem:
        """Atomically reserve inventory, insert OrderItem, and update Order total."""
        require_role(actor.user_role, {ROLE_MARKET_ADMIN, ROLE_BUYER}, "add order items")
        qty = validate_positive_float(quantity, "quantity")
        price = validate_positive_float(unit_price, "unit_price")

        def _execute(cursor: Any) -> OrderItem:
            order = self._order_dao.get_by_id(order_id, cursor=cursor)
            if order is None:
                raise NotFoundException(f"Order ID {order_id} not found.")
            if actor.user_role == ROLE_BUYER and actor.linked_buyer_id != order.buyer_id:
                raise AuthorizationException("Buyers may only modify their own orders.")
            if order.order_status in {ORDER_CANCELLED, ORDER_DELIVERED}:
                raise BusinessRuleException(f"Cannot add items to order in status '{order.order_status}'.")

            inv = self._inventory_dao.get_by_batch_id(batch_id, cursor=cursor, for_update=True)
            if inv is None:
                raise NotFoundException(f"Inventory not found for batch ID {batch_id}.")
            if not self._inventory_dao.reserve_stock(batch_id, qty, cursor=cursor):
                raise InsufficientInventoryException(batch_id, qty, inv.available_quantity)

            created_item = self._item_dao.create(
                OrderItem(order_id=order_id, batch_id=batch_id, quantity=qty, unit_price=price),
                cursor=cursor,
            )
            self._order_dao.adjust_total(order_id, created_item.subtotal, cursor=cursor)
            return created_item

        if self._db_manager is not None and hasattr(self._db_manager, "transaction"):
            with self._db_manager.transaction(isolation_level="SERIALIZABLE") as (_, cur):
                item = _execute(cur)
        else:
            item = _execute(None)

        self._audit.record(
            OP_ORDER_ITEM_ADDED,
            f"ORD-{order_id}",
            actor.user_code,
            {"item_id": item.item_id, "batch_id": batch_id, "quantity": qty, "subtotal": item.subtotal},
        )
        return item

    def remove_order_item(self, actor: AppUser, item_id: int) -> bool:
        """Atomically release reserved inventory, remove item, and decrement Order total."""
        require_role(actor.user_role, {ROLE_MARKET_ADMIN, ROLE_BUYER}, "remove order items")

        def _execute(cursor: Any) -> OrderItem:
            item = self._item_dao.get_by_id(item_id, cursor=cursor)
            if item is None:
                raise NotFoundException(f"Order item ID {item_id} not found.")
            order = self._order_dao.get_by_id(item.order_id, cursor=cursor)
            if order is None:
                raise NotFoundException(f"Order ID {item.order_id} not found.")
            if actor.user_role == ROLE_BUYER and actor.linked_buyer_id != order.buyer_id:
                raise AuthorizationException("Buyers may only modify their own orders.")
            if order.order_status in {ORDER_CANCELLED, ORDER_DELIVERED}:
                raise BusinessRuleException(f"Cannot remove items from order in status '{order.order_status}'.")

            if not self._inventory_dao.release_stock(item.batch_id, item.quantity, cursor=cursor):
                raise BusinessRuleException(f"Unable to release reserved stock for batch {item.batch_id}.")
            self._item_dao.delete(item_id, cursor=cursor)
            self._order_dao.adjust_total(item.order_id, -item.subtotal, cursor=cursor)
            return item

        if self._db_manager is not None and hasattr(self._db_manager, "transaction"):
            with self._db_manager.transaction(isolation_level="SERIALIZABLE") as (_, cur):
                removed = _execute(cur)
        else:
            removed = _execute(None)

        self._audit.record(
            OP_ORDER_ITEM_REMOVED,
            f"ORD-{removed.order_id}",
            actor.user_code,
            {"item_id": item_id, "batch_id": removed.batch_id, "released_qty": removed.quantity},
        )
        return True

    def transition_order_status(self, actor: AppUser, order_id: int, new_status: str) -> Order:
        """Enforce allowed order lifecycle transitions; releases stock on cancel and finalizes on delivery."""
        require_role(actor.user_role, {ROLE_MARKET_ADMIN}, "transition order status")

        def _execute(cursor: Any) -> Order:
            order = self._order_dao.get_by_id(order_id, cursor=cursor)
            if order is None:
                raise NotFoundException(f"Order ID {order_id} not found.")
            allowed = ALLOWED_ORDER_TRANSITIONS.get(order.order_status, frozenset())
            if new_status not in allowed:
                raise BusinessRuleException(
                    f"Cannot transition order {order_id} from '{order.order_status}' to '{new_status}'."
                )

            items = self._item_dao.get_by_order(order_id, cursor=cursor)
            if new_status == ORDER_CANCELLED:
                for it in items:
                    self._inventory_dao.release_stock(it.batch_id, it.quantity, cursor=cursor)
            elif new_status == ORDER_DELIVERED:
                for it in items:
                    self._inventory_dao.deduct_reserved_stock(it.batch_id, it.quantity, cursor=cursor)

            updated = self._order_dao.update_status(order_id, new_status, cursor=cursor)
            assert updated is not None
            return updated

        if self._db_manager is not None and hasattr(self._db_manager, "transaction"):
            with self._db_manager.transaction(isolation_level="SERIALIZABLE") as (_, cur):
                updated_order = _execute(cur)
        else:
            updated_order = _execute(None)

        op = OP_ORDER_CANCELLED if new_status == ORDER_CANCELLED else OP_ORDER_STATUS_UPDATED
        self._audit.record(
            op,
            f"ORD-{order_id}",
            actor.user_code,
            {"new_status": new_status, "total_amount": updated_order.total_amount},
        )
        return updated_order


class DeliveryService:
    def __init__(
        self,
        delivery_dao: IDeliveryDAO,
        order_dao: IOrderDAO,
        activity_log_service: ActivityLogService,
    ) -> None:
        self._delivery_dao = delivery_dao
        self._order_dao = order_dao
        self._audit = activity_log_service

    def create_delivery(
        self,
        actor: AppUser,
        order_id: int,
        delivery_address: str,
        transport_cost: Optional[float] = None,
    ) -> Delivery:
        require_role(actor.user_role, {ROLE_MARKET_ADMIN}, "create deliveries")
        if self._order_dao.get_by_id(order_id) is None:
            raise NotFoundException(f"Order ID {order_id} not found.")
        created = self._delivery_dao.create(
            Delivery(
                order_id=order_id,
                delivery_address=delivery_address,
                delivery_status=DELIVERY_PENDING,
                transport_cost=transport_cost,
            )
        )
        self._audit.record(
            OP_DELIVERY_CREATED,
            f"DEL-{created.delivery_id}",
            actor.user_code,
            {"order_id": order_id, "status": created.delivery_status},
        )
        return created

    def list_deliveries(self) -> List[Delivery]:
        return self._delivery_dao.get_all()

    def update_status(self, actor: AppUser, delivery_id: int, new_status: str) -> Delivery:
        require_role(actor.user_role, {ROLE_MARKET_ADMIN}, "update delivery status")
        existing = self._delivery_dao.get_by_id(delivery_id)
        if existing is None:
            raise NotFoundException(f"Delivery ID {delivery_id} not found.")
        allowed = ALLOWED_DELIVERY_TRANSITIONS.get(existing.delivery_status, frozenset())
        if new_status != existing.delivery_status and new_status not in allowed:
            raise BusinessRuleException(
                f"Cannot transition delivery {delivery_id} from '{existing.delivery_status}' to '{new_status}'."
            )

        now = datetime.now()
        dispatch_dt = existing.dispatch_date or (now if new_status == DELIVERY_DISPATCHED else None)
        delivered_dt = existing.delivered_date or (now if new_status == DELIVERY_DELIVERED else None)
        updated = self._delivery_dao.update(
            delivery_id,
            Delivery(
                order_id=existing.order_id,
                delivery_address=existing.delivery_address,
                delivery_status=new_status,
                dispatch_date=dispatch_dt,
                delivered_date=delivered_dt,
                transport_cost=existing.transport_cost,
            ),
        )
        assert updated is not None
        self._audit.record(
            OP_DELIVERY_UPDATED,
            f"DEL-{delivery_id}",
            actor.user_code,
            {"order_id": updated.order_id, "new_status": new_status},
        )
        return updated


class TraceabilityService:
    def __init__(
        self,
        trace_dao: ITraceabilityDAO,
        batch_dao: IHarvestBatchDAO,
        activity_log_service: ActivityLogService,
    ) -> None:
        self._trace_dao = trace_dao
        self._batch_dao = batch_dao
        self._audit = activity_log_service

    def add_event(
        self,
        actor: AppUser,
        batch_id: int,
        event_type: str,
        event_description: Optional[str] = None,
        location: Optional[str] = None,
    ) -> TraceabilityEvent:
        require_role(actor.user_role, {ROLE_MARKET_ADMIN, ROLE_FARMER}, "add traceability events")
        if self._batch_dao.get_by_id(batch_id) is None:
            raise NotFoundException(f"Harvest batch ID {batch_id} not found.")
        created = self._trace_dao.create(
            TraceabilityEvent(
                batch_id=batch_id,
                event_type=event_type,
                event_description=event_description,
                location=location,
            )
        )
        self._audit.record(
            OP_TRACE_EVENT_ADDED,
            f"BAT-{batch_id}",
            actor.user_code,
            {"trace_id": created.trace_id, "event_type": created.event_type, "location": created.location},
        )
        return created

    def list_events(self, batch_id: Optional[int] = None) -> List[TraceabilityEvent]:
        if batch_id is not None:
            return self._trace_dao.get_by_batch(batch_id)
        return self._trace_dao.get_all()


class FreshnessAnalyticsService:
    """Wraps the trained ML freshness model and persists dynamic price recommendations."""

    def __init__(
        self,
        batch_dao: IHarvestBatchDAO,
        produce_dao: IProduceDAO,
        price_dao: IPriceRecommendationDAO,
        activity_log_service: ActivityLogService,
        predictor_fn: Optional[Callable[[str, int, float, float, float], float]] = None,
        classifier_fn: Optional[Callable[[float], str]] = None,
    ) -> None:
        self._batch_dao = batch_dao
        self._produce_dao = produce_dao
        self._price_dao = price_dao
        self._audit = activity_log_service
        self._predictor_fn = predictor_fn
        self._classifier_fn = classifier_fn

    def _predict(self, produce_type: str, age_days: int, temp: float, humidity: float, quality: float) -> float:
        if self._predictor_fn is not None:
            return float(self._predictor_fn(produce_type, age_days, temp, humidity, quality))
        from app.ai.freshness_service import predict_freshness
        return float(predict_freshness(produce_type, age_days, temp, humidity, quality))

    def _classify(self, remaining_days: float) -> str:
        if self._classifier_fn is not None:
            return str(self._classifier_fn(remaining_days))
        from app.ai.freshness_classifier import classify_freshness
        return str(classify_freshness(remaining_days))

    @staticmethod
    def _infer_produce_type(produce_name: str) -> str:
        lowered = produce_name.lower()
        for ptype in SUPPORTED_PRODUCE_TYPES:
            if ptype.lower() in lowered:
                return ptype
        raise ValidationException(
            f"Unsupported produce type '{produce_name}'. Supported: {', '.join(SUPPORTED_PRODUCE_TYPES)}."
        )

    def predict_manual(
        self,
        actor: AppUser,
        produce_type: str,
        harvest_age_days: int,
        storage_temperature: float,
        humidity: float,
        initial_quality: float,
    ) -> Dict[str, Any]:
        if harvest_age_days < 0:
            raise ValidationException("Harvest age days cannot be negative.")
        valid_hum = validate_humidity(humidity)
        valid_q = validate_quality_score(initial_quality)
        days = round(max(0.0, self._predict(produce_type, harvest_age_days, float(storage_temperature), valid_hum, valid_q)), 2)
        status = self._classify(days)
        result = {
            "produce_type": produce_type,
            "harvest_age_days": harvest_age_days,
            "storage_temperature": float(storage_temperature),
            "humidity": valid_hum,
            "initial_quality": valid_q,
            "predicted_remaining_shelf_life_days": days,
            "freshness_status": status,
            "unit": "days",
        }
        self._audit.record(
            OP_FRESHNESS_PREDICTED,
            f"AI-{produce_type.upper()}",
            actor.user_code,
            {"remaining_days": days, "status": status},
        )
        return result

    def predict_batch(self, actor: AppUser, batch_id: int) -> Dict[str, Any]:
        batch = self._batch_dao.get_by_id(batch_id)
        if batch is None:
            raise NotFoundException(f"Harvest batch ID {batch_id} not found.")
        if batch.storage_temperature is None or batch.humidity is None or batch.initial_quality is None:
            raise ValidationException(
                f"Batch {batch_id} is missing storage_temperature, humidity, or initial_quality telemetry."
            )
        age_days = (date.today() - batch.harvest_date).days
        if age_days < 0:
            raise ValidationException("Batch harvest date cannot be in the future.")
        ptype = self._infer_produce_type(batch.produce_name or "")
        days = round(
            max(0.0, self._predict(ptype, age_days, batch.storage_temperature, batch.humidity, batch.initial_quality)),
            2,
        )
        status = self._classify(days)
        result = {
            "batch_id": batch_id,
            "produce_name": batch.produce_name,
            "produce_type": ptype,
            "harvest_age_days": age_days,
            "storage_temperature": batch.storage_temperature,
            "humidity": batch.humidity,
            "initial_quality": batch.initial_quality,
            "predicted_remaining_shelf_life_days": days,
            "freshness_status": status,
            "unit": "days",
        }
        self._audit.record(
            OP_FRESHNESS_PREDICTED,
            f"BAT-{batch_id}",
            actor.user_code,
            {"remaining_days": days, "status": status, "produce_type": ptype},
        )
        return result

    def generate_price_recommendation(
        self, actor: AppUser, produce_id: int, base_price: float, remaining_shelf_life_days: float
    ) -> PriceRecommendation:
        require_role(actor.user_role, {ROLE_MARKET_ADMIN, ROLE_FARMER}, "generate price recommendations")
        produce = self._produce_dao.get_by_id(produce_id)
        if produce is None:
            raise NotFoundException(f"Produce ID {produce_id} not found.")
        base = validate_positive_float(base_price, "base_price")

        # Use ML demand-elasticity optimizer when produce type & trained demand model are available
        recommended: Optional[float] = None
        reason = ""
        model_version = "freshness-rf-v2.0"
        try:
            ptype = self._infer_produce_type(produce.produce_name)
            from app.ai.demand_service import is_demand_model_loaded, optimize_dynamic_price
            if is_demand_model_loaded():
                opt = optimize_dynamic_price(
                    produce_type=ptype,
                    base_price=base,
                    remaining_shelf_life_days=remaining_shelf_life_days,
                )
                recommended = float(opt["recommended_price"])
                reason = str(opt["reason"])[:300]
                model_version = "demand-gbr-v1.0+freshness-v2.0"
        except Exception:
            recommended = None

        status = self._classify(remaining_shelf_life_days)
        if recommended is None:
            if status == "Fresh":
                multiplier, reason = 1.10, f"Freshness HIGH ({remaining_shelf_life_days:.1f}d left): +10% quality premium"
            elif status == "Moderate":
                multiplier, reason = 0.95, f"Freshness MODERATE ({remaining_shelf_life_days:.1f}d left): -5% quick-sale pricing"
            else:
                multiplier, reason = 0.75, f"Freshness LOW ({remaining_shelf_life_days:.1f}d left): -25% clearance discount"
            recommended = round(base * multiplier, 2)

        created = self._price_dao.create(
            PriceRecommendation(
                produce_id=produce_id,
                recommended_price=recommended,
                model_version=model_version,
                recommendation_reason=reason,
            )
        )
        self._audit.record(
            OP_PRICE_RECOMMENDED,
            f"PRD-{produce_id}",
            actor.user_code,
            {"base_price": base, "recommended_price": recommended, "freshness_status": status, "model_version": model_version},
        )
        return created

    def list_price_recommendations(self) -> List[PriceRecommendation]:
        return self._price_dao.get_all()


class ReportService:
    """Delivers analytical R1-R3 marketplace reports."""

    def __init__(self, report_dao: IReportDAO) -> None:
        self._report_dao = report_dao

    def get_r1_farmer_sales(self) -> List[Dict[str, Any]]:
        return self._report_dao.get_r1_farmer_sales()

    def get_r2_batch_inventory_risk(self) -> List[Dict[str, Any]]:
        return self._report_dao.get_r2_batch_inventory_risk()

    def get_r3_top_produce_demand(self) -> List[Dict[str, Any]]:
        return self._report_dao.get_r3_top_produce_demand()
