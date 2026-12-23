"""In-memory fakes and pytest fixtures for AgroMarket capstone unit tests."""

from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional

import pytest

from entity.app_user import AppUser
from entity.buyer import Buyer
from entity.delivery import Delivery
from entity.farmer import Farmer
from entity.harvest_batch import HarvestBatch
from entity.inventory import Inventory
from entity.order import Order, OrderItem
from entity.produce import Produce
from entity.traceability import PriceRecommendation, TraceabilityEvent
from logging_service.activity_log_service import ActivityLogService
from logging_service.activity_logger import ActivityLogger
from main.context import ApplicationContext
from service.implementations import (
    AuthService,
    BuyerService,
    DeliveryService,
    FarmerService,
    FreshnessAnalyticsService,
    HarvestBatchService,
    IntelligenceService,
    InventoryService,
    OrderService,
    ProduceService,
    ReportService,
    TraceabilityService,
)
from util.security import hash_password


class FakeInsertResult:
    def __init__(self, inserted_id: str) -> None:
        self.inserted_id = inserted_id


class FakeCursor:
    def __init__(self, docs: List[Dict[str, Any]]) -> None:
        self._docs = docs

    def sort(self, field: str, direction: int) -> "FakeCursor":
        self._docs = sorted(self._docs, key=lambda d: d.get(field), reverse=(direction < 0))
        return self

    def limit(self, n: int) -> "FakeCursor":
        self._docs = self._docs[:n]
        return self

    def __iter__(self):
        return iter(self._docs)


class FakeMongoCollection:
    def __init__(self) -> None:
        self.docs: List[Dict[str, Any]] = []

    def insert_one(self, doc: Dict[str, Any]) -> FakeInsertResult:
        oid = f"fake-{len(self.docs) + 1}"
        stored = dict(doc)
        stored["_id"] = oid
        self.docs.append(stored)
        return FakeInsertResult(oid)

    def find(self, query: Dict[str, Any]) -> FakeCursor:
        matched = []
        for d in self.docs:
            ok = True
            for k, v in query.items():
                if isinstance(v, dict):
                    ts = d.get(k)
                    if "$exists" in v:
                        exists = k in d and d[k] is not None
                        if exists != bool(v["$exists"]):
                            ok = False
                    if "$gte" in v and (ts is None or ts < v["$gte"]):
                        ok = False
                    if "$lte" in v and (ts is None or ts > v["$lte"]):
                        ok = False
                elif d.get(k) != v:
                    ok = False
            if ok:
                matched.append(dict(d))
        return FakeCursor(matched)

    def aggregate(self, pipeline: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        counts: Dict[str, int] = {}
        for d in self.docs:
            op = d.get("operation_name", "UNKNOWN")
            counts[op] = counts.get(op, 0) + 1
        rows = [{"operation_name": op, "count": cnt} for op, cnt in counts.items()]
        return sorted(rows, key=lambda r: (-r["count"], r["operation_name"]))


class InMemoryUserDAO:
    def __init__(self) -> None:
        self.items: Dict[int, AppUser] = {}
        self.next_id = 1

    def create(self, user: AppUser, cursor: Any = None) -> AppUser:
        uid = self.next_id
        self.next_id += 1
        created = AppUser(
            user_id=uid,
            user_code=user.user_code,
            full_name=user.full_name,
            email=user.email,
            password_hash=user.password_hash,
            user_role=user.user_role,
            account_status=user.account_status,
            linked_farmer_id=user.linked_farmer_id,
            linked_buyer_id=user.linked_buyer_id,
            created_at=datetime.now(timezone.utc),
        )
        self.items[uid] = created
        return created

    def get_by_id(self, user_id: int) -> Optional[AppUser]:
        return self.items.get(user_id)

    def get_by_identifier(self, identifier: str) -> Optional[AppUser]:
        low = identifier.strip().lower()
        return next(
            (u for u in self.items.values() if u.email.lower() == low or u.user_code.lower() == low),
            None,
        )

    def get_all(self) -> List[AppUser]:
        return list(self.items.values())

    def get_pending(self) -> List[AppUser]:
        return [u for u in self.items.values() if u.account_status == "PENDING"]

    def update_status(
        self,
        user_id: int,
        account_status: str,
        linked_farmer_id: Optional[int] = None,
        linked_buyer_id: Optional[int] = None,
        cursor: Any = None,
    ) -> Optional[AppUser]:
        u = self.items.get(user_id)
        if not u:
            return None
        updated = AppUser(
            user_id=u.user_id,
            user_code=u.user_code,
            full_name=u.full_name,
            email=u.email,
            password_hash=u.password_hash,
            user_role=u.user_role,
            account_status=account_status,
            linked_farmer_id=linked_farmer_id if linked_farmer_id is not None else u.linked_farmer_id,
            linked_buyer_id=linked_buyer_id if linked_buyer_id is not None else u.linked_buyer_id,
            created_at=u.created_at,
        )
        self.items[user_id] = updated
        return updated


class InMemoryFarmerDAO:
    def __init__(self) -> None:
        self.items: Dict[int, Farmer] = {}
        self.next_id = 1

    def create(self, farmer: Farmer, cursor: Any = None) -> Farmer:
        fid = self.next_id
        self.next_id += 1
        c = Farmer(farmer.farmer_name, farmer.phone, farmer.email, farmer.address, farmer_id=fid)
        self.items[fid] = c
        return c

    def get_by_id(self, farmer_id: int) -> Optional[Farmer]:
        return self.items.get(farmer_id)

    def get_all(self) -> List[Farmer]:
        return list(self.items.values())

    def update(self, farmer_id: int, farmer: Farmer, cursor: Any = None) -> Optional[Farmer]:
        if farmer_id not in self.items:
            return None
        u = Farmer(farmer.farmer_name, farmer.phone, farmer.email, farmer.address, farmer_id=farmer_id)
        self.items[farmer_id] = u
        return u

    def delete(self, farmer_id: int, cursor: Any = None) -> bool:
        return self.items.pop(farmer_id, None) is not None


class InMemoryBuyerDAO:
    def __init__(self) -> None:
        self.items: Dict[int, Buyer] = {}
        self.next_id = 1

    def create(self, buyer: Buyer, cursor: Any = None) -> Buyer:
        bid = self.next_id
        self.next_id += 1
        c = Buyer(buyer.buyer_name, buyer.phone, buyer.email, buyer.address, buyer_id=bid)
        self.items[bid] = c
        return c

    def get_by_id(self, buyer_id: int) -> Optional[Buyer]:
        return self.items.get(buyer_id)

    def get_all(self) -> List[Buyer]:
        return list(self.items.values())

    def update(self, buyer_id: int, buyer: Buyer, cursor: Any = None) -> Optional[Buyer]:
        if buyer_id not in self.items:
            return None
        u = Buyer(buyer.buyer_name, buyer.phone, buyer.email, buyer.address, buyer_id=buyer_id)
        self.items[buyer_id] = u
        return u

    def delete(self, buyer_id: int, cursor: Any = None) -> bool:
        return self.items.pop(buyer_id, None) is not None


class InMemoryProduceDAO:
    def __init__(self, farmer_dao: InMemoryFarmerDAO) -> None:
        self.farmer_dao = farmer_dao
        self.items: Dict[int, Produce] = {}
        self.next_id = 1

    def create(self, produce: Produce, cursor: Any = None) -> Produce:
        pid = self.next_id
        self.next_id += 1
        f = self.farmer_dao.get_by_id(produce.farmer_id)
        c = Produce(produce.farmer_id, produce.produce_name, produce.unit, produce.category, produce.description, produce_id=pid, farmer_name=f.farmer_name if f else None)
        self.items[pid] = c
        return c

    def get_by_id(self, produce_id: int) -> Optional[Produce]:
        return self.items.get(produce_id)

    def get_all(self) -> List[Produce]:
        return list(self.items.values())

    def get_by_farmer(self, farmer_id: int) -> List[Produce]:
        return [p for p in self.items.values() if p.farmer_id == farmer_id]

    def update(self, produce_id: int, produce: Produce, cursor: Any = None) -> Optional[Produce]:
        if produce_id not in self.items:
            return None
        u = Produce(produce.farmer_id, produce.produce_name, produce.unit, produce.category, produce.description, produce_id=produce_id)
        self.items[produce_id] = u
        return u

    def delete(self, produce_id: int, cursor: Any = None) -> bool:
        return self.items.pop(produce_id, None) is not None


class InMemoryBatchDAO:
    def __init__(self, produce_dao: InMemoryProduceDAO) -> None:
        self.produce_dao = produce_dao
        self.items: Dict[int, HarvestBatch] = {}
        self.next_id = 1

    def create(self, b: HarvestBatch, cursor: Any = None) -> HarvestBatch:
        bid = self.next_id
        self.next_id += 1
        p = self.produce_dao.get_by_id(b.produce_id)
        c = HarvestBatch(b.produce_id, b.harvest_date, b.quantity, b.storage_temperature, b.expected_expiry_date, b.batch_status, b.humidity, b.initial_quality, batch_id=bid, produce_name=p.produce_name if p else None)
        self.items[bid] = c
        return c

    def get_by_id(self, batch_id: int, cursor: Any = None) -> Optional[HarvestBatch]:
        return self.items.get(batch_id)

    def get_all(self) -> List[HarvestBatch]:
        return list(self.items.values())

    def get_by_farmer(self, farmer_id: int) -> List[HarvestBatch]:
        pids = {p.produce_id for p in self.produce_dao.get_by_farmer(farmer_id)}
        return [b for b in self.items.values() if b.produce_id in pids]

    def update(self, batch_id: int, b: HarvestBatch, cursor: Any = None) -> Optional[HarvestBatch]:
        if batch_id not in self.items:
            return None
        p = self.produce_dao.get_by_id(b.produce_id)
        u = HarvestBatch(b.produce_id, b.harvest_date, b.quantity, b.storage_temperature, b.expected_expiry_date, b.batch_status, b.humidity, b.initial_quality, batch_id=batch_id, produce_name=p.produce_name if p else None)
        self.items[batch_id] = u
        return u

    def delete(self, batch_id: int, cursor: Any = None) -> bool:
        return self.items.pop(batch_id, None) is not None


class InMemoryInventoryDAO:
    def __init__(self, batch_dao: InMemoryBatchDAO) -> None:
        self.batch_dao = batch_dao
        self.items: Dict[int, Inventory] = {}
        self.next_id = 1

    def create(self, inv: Inventory, cursor: Any = None) -> Inventory:
        iid = self.next_id
        self.next_id += 1
        b = self.batch_dao.get_by_id(inv.batch_id)
        c = Inventory(inv.batch_id, inv.available_quantity, inv.reserved_quantity, inventory_id=iid, produce_id=b.produce_id if b else None, produce_name=b.produce_name if b else None)
        self.items[iid] = c
        return c

    def get_by_id(self, inventory_id: int) -> Optional[Inventory]:
        return self.items.get(inventory_id)

    def get_by_batch_id(self, batch_id: int, cursor: Any = None, for_update: bool = False) -> Optional[Inventory]:
        return next((i for i in self.items.values() if i.batch_id == batch_id), None)

    def get_all(self) -> List[Inventory]:
        return list(self.items.values())

    def update(self, inventory_id: int, avail: float, res: float, cursor: Any = None) -> Optional[Inventory]:
        cur = self.items.get(inventory_id)
        if not cur:
            return None
        cur.available_quantity = avail
        cur.reserved_quantity = res
        return cur

    def reserve_stock(self, batch_id: int, qty: float, cursor: Any = None) -> bool:
        inv = self.get_by_batch_id(batch_id)
        if not inv or inv.available_quantity < qty:
            return False
        inv.available_quantity -= qty
        inv.reserved_quantity += qty
        return True

    def release_stock(self, batch_id: int, qty: float, cursor: Any = None) -> bool:
        inv = self.get_by_batch_id(batch_id)
        if not inv or inv.reserved_quantity < qty:
            return False
        inv.available_quantity += qty
        inv.reserved_quantity -= qty
        return True

    def deduct_reserved_stock(self, batch_id: int, qty: float, cursor: Any = None) -> bool:
        inv = self.get_by_batch_id(batch_id)
        if not inv or inv.reserved_quantity < qty:
            return False
        inv.reserved_quantity -= qty
        return True


class InMemoryOrderDAO:
    def __init__(self, buyer_dao: InMemoryBuyerDAO) -> None:
        self.buyer_dao = buyer_dao
        self.items: Dict[int, Order] = {}
        self.next_id = 1

    def create(self, o: Order, cursor: Any = None) -> Order:
        oid = self.next_id
        self.next_id += 1
        b = self.buyer_dao.get_by_id(o.buyer_id)
        c = Order(o.buyer_id, o.order_status, o.total_amount, order_id=oid, order_date=datetime.now(), buyer_name=b.buyer_name if b else None)
        self.items[oid] = c
        return c

    def get_by_id(self, order_id: int, cursor: Any = None) -> Optional[Order]:
        return self.items.get(order_id)

    def get_all(self) -> List[Order]:
        return list(self.items.values())

    def get_by_buyer(self, buyer_id: int) -> List[Order]:
        return [o for o in self.items.values() if o.buyer_id == buyer_id]

    def adjust_total(self, order_id: int, delta: float, cursor: Any = None) -> bool:
        o = self.items.get(order_id)
        if not o:
            return False
        o.total_amount = max(0.0, o.total_amount + delta)
        return True

    def update_status(self, order_id: int, status: str, cursor: Any = None) -> Optional[Order]:
        o = self.items.get(order_id)
        if not o:
            return None
        o.order_status = status
        return o


class InMemoryOrderItemDAO:
    def __init__(self) -> None:
        self.items: Dict[int, OrderItem] = {}
        self.next_id = 1

    def create(self, it: OrderItem, cursor: Any = None) -> OrderItem:
        iid = self.next_id
        self.next_id += 1
        c = OrderItem(it.order_id, it.batch_id, it.quantity, it.unit_price, item_id=iid)
        self.items[iid] = c
        return c

    def get_by_id(self, item_id: int, cursor: Any = None) -> Optional[OrderItem]:
        return self.items.get(item_id)

    def get_all(self) -> List[OrderItem]:
        return list(self.items.values())

    def get_by_order(self, order_id: int, cursor: Any = None) -> List[OrderItem]:
        return [i for i in self.items.values() if i.order_id == order_id]

    def update(self, item_id: int, qty: float, price: float, cursor: Any = None) -> Optional[OrderItem]:
        it = self.items.get(item_id)
        if not it:
            return None
        u = OrderItem(it.order_id, it.batch_id, qty, price, item_id=item_id)
        self.items[item_id] = u
        return u

    def delete(self, item_id: int, cursor: Any = None) -> bool:
        return self.items.pop(item_id, None) is not None


class InMemoryDeliveryDAO:
    def __init__(self) -> None:
        self.items: Dict[int, Delivery] = {}
        self.next_id = 1

    def create(self, d: Delivery, cursor: Any = None) -> Delivery:
        did = self.next_id
        self.next_id += 1
        c = Delivery(d.order_id, d.delivery_address, d.delivery_status, d.dispatch_date, d.delivered_date, d.transport_cost, delivery_id=did)
        self.items[did] = c
        return c

    def get_by_id(self, delivery_id: int) -> Optional[Delivery]:
        return self.items.get(delivery_id)

    def get_all(self) -> List[Delivery]:
        return list(self.items.values())

    def get_by_order(self, order_id: int) -> List[Delivery]:
        return [d for d in self.items.values() if d.order_id == order_id]

    def update(self, delivery_id: int, d: Delivery, cursor: Any = None) -> Optional[Delivery]:
        if delivery_id not in self.items:
            return None
        u = Delivery(d.order_id, d.delivery_address, d.delivery_status, d.dispatch_date, d.delivered_date, d.transport_cost, delivery_id=delivery_id)
        self.items[delivery_id] = u
        return u

    def delete(self, delivery_id: int, cursor: Any = None) -> bool:
        return self.items.pop(delivery_id, None) is not None


class InMemoryTraceDAO:
    def __init__(self) -> None:
        self.items: Dict[int, TraceabilityEvent] = {}
        self.next_id = 1

    def create(self, e: TraceabilityEvent, cursor: Any = None) -> TraceabilityEvent:
        tid = self.next_id
        self.next_id += 1
        c = TraceabilityEvent(e.batch_id, e.event_type, e.event_description, datetime.now(), e.location, trace_id=tid)
        self.items[tid] = c
        return c

    def get_by_id(self, trace_id: int) -> Optional[TraceabilityEvent]:
        return self.items.get(trace_id)

    def get_all(self) -> List[TraceabilityEvent]:
        return list(self.items.values())

    def get_by_batch(self, batch_id: int) -> List[TraceabilityEvent]:
        return [e for e in self.items.values() if e.batch_id == batch_id]

    def delete(self, trace_id: int, cursor: Any = None) -> bool:
        return self.items.pop(trace_id, None) is not None


class InMemoryPriceDAO:
    def __init__(self) -> None:
        self.items: List[PriceRecommendation] = []

    def create(self, r: PriceRecommendation, cursor: Any = None) -> PriceRecommendation:
        c = PriceRecommendation(r.produce_id, r.recommended_price, r.model_version, r.recommendation_reason, recommendation_id=len(self.items) + 1, prediction_date=datetime.now())
        self.items.append(c)
        return c

    def get_all(self) -> List[PriceRecommendation]:
        return list(self.items)

    def get_by_produce(self, produce_id: int) -> List[PriceRecommendation]:
        return [r for r in self.items if r.produce_id == produce_id]


class InMemoryReportDAO:
    def get_r1_farmer_sales(self) -> List[Dict[str, Any]]:
        return [{"farmer_id": 1, "farmer_name": "Ravi Kumar", "produce_count": 1, "batch_count": 1, "total_quantity_sold": 10.0, "total_revenue": 400.0}]

    def get_r2_batch_inventory_risk(self) -> List[Dict[str, Any]]:
        return [{"batch_id": 1, "produce_name": "Fresh Tomato", "farmer_name": "Ravi Kumar", "batch_quantity": 100.0, "available_quantity": 80.0, "reserved_quantity": 20.0, "utilization_pct": 20.0, "expected_expiry_date": "2026-12-30", "days_to_expiry": 7, "batch_status": "Available", "risk_level": "LOW"}]

    def get_r3_top_produce_demand(self) -> List[Dict[str, Any]]:
        return [{"demand_rank": 1, "produce_id": 1, "produce_name": "Fresh Tomato", "category": "Vegetable", "order_lines_count": 2, "total_units_ordered": 10.0, "avg_unit_price": 40.0, "gross_sales_value": 400.0}]


@pytest.fixture
def app_ctx() -> Dict[str, Any]:
    col = FakeMongoCollection()
    audit = ActivityLogService(ActivityLogger(collection=col))
    user_dao = InMemoryUserDAO()
    farmer_dao = InMemoryFarmerDAO()
    buyer_dao = InMemoryBuyerDAO()
    produce_dao = InMemoryProduceDAO(farmer_dao)
    batch_dao = InMemoryBatchDAO(produce_dao)
    inv_dao = InMemoryInventoryDAO(batch_dao)
    order_dao = InMemoryOrderDAO(buyer_dao)
    item_dao = InMemoryOrderItemDAO()
    delivery_dao = InMemoryDeliveryDAO()
    trace_dao = InMemoryTraceDAO()
    price_dao = InMemoryPriceDAO()
    report_dao = InMemoryReportDAO()

    farmer = farmer_dao.create(Farmer("Ravi Kumar", "9876543210", "ravi@agro.local", "Vijayawada"))
    buyer = buyer_dao.create(Buyer("Priya Sharma", "9000000003", "priya@agro.local", "Chennai"))
    produce = produce_dao.create(Produce(farmer.farmer_id, "Premium Fresh Tomato", "kg", "Vegetable"))
    batch = batch_dao.create(HarvestBatch(produce.produce_id, date.today(), 100.0, 4.0, None, "Available", 80.0, 8.5))
    inv_dao.create(Inventory(batch.batch_id, 100.0, 0.0))

    admin_user = user_dao.create(AppUser("ADM-001", "Admin", "admin@agro.local", hash_password("Admin@123"), "MARKET_ADMIN"))
    farmer_user = user_dao.create(AppUser("FRM-001", "Ravi Kumar", "ravi@agro.local", hash_password("Farmer@123"), "FARMER", linked_farmer_id=farmer.farmer_id))
    buyer_user = user_dao.create(AppUser("BUY-001", "Priya Sharma", "priya@agro.local", hash_password("Buyer@123"), "BUYER", linked_buyer_id=buyer.buyer_id))

    freshness_svc = FreshnessAnalyticsService(
        batch_dao,
        produce_dao,
        price_dao,
        audit,
        predictor_fn=lambda p, a, t, h, q: 7.5 if p == "Tomato" else 3.0,
        classifier_fn=lambda d: "Fresh" if d > 5 else ("Moderate" if d >= 2 else "Low"),
    )

    context = ApplicationContext(
        auth_service=AuthService(user_dao, farmer_dao, buyer_dao, audit),
        farmer_service=FarmerService(farmer_dao, audit),
        buyer_service=BuyerService(buyer_dao, audit),
        produce_service=ProduceService(produce_dao, farmer_dao, audit),
        batch_service=HarvestBatchService(batch_dao, produce_dao, inv_dao, audit),
        inventory_service=InventoryService(inv_dao, batch_dao, audit),
        order_service=OrderService(order_dao, item_dao, inv_dao, buyer_dao, audit),
        delivery_service=DeliveryService(delivery_dao, order_dao, audit),
        traceability_service=TraceabilityService(trace_dao, batch_dao, audit),
        freshness_service=freshness_svc,
        report_service=ReportService(report_dao),
        activity_log_service=audit,
        intelligence_service=IntelligenceService(
            batch_dao,
            inv_dao,
            produce_dao,
            report_dao,
            audit,
            predictor_fn=lambda p, a, t, h, q: 7.5 if p == "Tomato" else 3.0,
        ),
    )
    return {
        "context": context,
        "mongo_col": col,
        "admin": admin_user,
        "farmer_user": farmer_user,
        "buyer_user": buyer_user,
        "farmer": farmer,
        "buyer": buyer,
        "produce": produce,
        "batch": batch,
    }
