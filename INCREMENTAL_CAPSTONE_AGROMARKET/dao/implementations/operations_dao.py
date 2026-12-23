"""SQL Server DAO implementations for Orders, OrderItem, Delivery, Traceability, PriceRecommendation, and Reports."""

from typing import Any, Dict, List, Optional

from dao.implementations.base_dao import BaseSQLDAO
from dao.interfaces.dao_interfaces import (
    IDeliveryDAO,
    IOrderDAO,
    IOrderItemDAO,
    IPriceRecommendationDAO,
    IReportDAO,
    ITraceabilityDAO,
)
from entity.delivery import Delivery
from entity.order import Order, OrderItem
from entity.traceability import PriceRecommendation, TraceabilityEvent


class OrderDAO(BaseSQLDAO, IOrderDAO):
    @staticmethod
    def _map(row: Any) -> Order:
        return Order(
            order_id=row[0],
            buyer_id=row[1],
            buyer_name=row[2],
            order_date=row[3],
            total_amount=float(row[4] or 0),
            order_status=row[5] or "Pending",
        )

    def create(self, order: Order, cursor: Any = None) -> Order:
        sql = """
            INSERT INTO dbo.Orders (buyer_id, order_date, total_amount, order_status)
            OUTPUT INSERTED.order_id, INSERTED.buyer_id, CAST(NULL AS NVARCHAR(100)),
                   INSERTED.order_date, INSERTED.total_amount, INSERTED.order_status
            VALUES (?, SYSDATETIME(), 0, ?)
        """
        return self._execute_returning_one(sql, (order.buyer_id, order.order_status), self._map, cursor=cursor)

    def get_by_id(self, order_id: int, cursor: Any = None) -> Optional[Order]:
        sql = """
            SELECT o.order_id, o.buyer_id, b.buyer_name, o.order_date, o.total_amount, o.order_status
            FROM dbo.Orders o
            INNER JOIN dbo.Buyer b ON o.buyer_id = b.buyer_id
            WHERE o.order_id = ?
        """
        return self._fetch_one(sql, (order_id,), self._map, cursor=cursor)

    def get_all(self) -> List[Order]:
        sql = """
            SELECT o.order_id, o.buyer_id, b.buyer_name, o.order_date, o.total_amount, o.order_status
            FROM dbo.Orders o
            INNER JOIN dbo.Buyer b ON o.buyer_id = b.buyer_id
            ORDER BY o.order_id DESC
        """
        return self._fetch_all(sql, (), self._map)

    def get_by_buyer(self, buyer_id: int) -> List[Order]:
        sql = """
            SELECT o.order_id, o.buyer_id, b.buyer_name, o.order_date, o.total_amount, o.order_status
            FROM dbo.Orders o
            INNER JOIN dbo.Buyer b ON o.buyer_id = b.buyer_id
            WHERE o.buyer_id = ?
            ORDER BY o.order_id DESC
        """
        return self._fetch_all(sql, (buyer_id,), self._map)

    def adjust_total(self, order_id: int, delta_amount: float, cursor: Any = None) -> bool:
        sql = """
            UPDATE dbo.Orders
            SET total_amount = CASE
                WHEN ISNULL(total_amount, 0) + ? < 0 THEN 0
                ELSE ISNULL(total_amount, 0) + ?
            END
            WHERE order_id = ?
        """
        return self._execute_rowcount(sql, (delta_amount, delta_amount, order_id), cursor=cursor) > 0

    def update_status(self, order_id: int, order_status: str, cursor: Any = None) -> Optional[Order]:
        sql = """
            UPDATE dbo.Orders
            SET order_status = ?
            OUTPUT INSERTED.order_id, INSERTED.buyer_id, CAST(NULL AS NVARCHAR(100)),
                   INSERTED.order_date, INSERTED.total_amount, INSERTED.order_status
            WHERE order_id = ?
        """
        return self._fetch_one(sql, (order_status, order_id), self._map, cursor=cursor)


class OrderItemDAO(BaseSQLDAO, IOrderItemDAO):
    @staticmethod
    def _map(row: Any) -> OrderItem:
        return OrderItem(
            item_id=row[0],
            order_id=row[1],
            batch_id=row[2],
            produce_name=row[3],
            quantity=float(row[4]),
            unit_price=float(row[5]),
            subtotal=float(row[6] or 0),
        )

    def create(self, item: OrderItem, cursor: Any = None) -> OrderItem:
        sql = """
            INSERT INTO dbo.OrderItem (order_id, batch_id, quantity, unit_price)
            OUTPUT INSERTED.item_id, INSERTED.order_id, INSERTED.batch_id, CAST(NULL AS NVARCHAR(100)),
                   INSERTED.quantity, INSERTED.unit_price, INSERTED.subtotal
            VALUES (?, ?, ?, ?)
        """
        return self._execute_returning_one(
            sql, (item.order_id, item.batch_id, item.quantity, item.unit_price), self._map, cursor=cursor
        )

    def get_by_id(self, item_id: int, cursor: Any = None) -> Optional[OrderItem]:
        sql = """
            SELECT oi.item_id, oi.order_id, oi.batch_id, p.produce_name,
                   oi.quantity, oi.unit_price, oi.subtotal
            FROM dbo.OrderItem oi
            INNER JOIN dbo.HarvestBatch hb ON oi.batch_id = hb.batch_id
            INNER JOIN dbo.Produce p ON hb.produce_id = p.produce_id
            WHERE oi.item_id = ?
        """
        return self._fetch_one(sql, (item_id,), self._map, cursor=cursor)

    def get_all(self) -> List[OrderItem]:
        sql = """
            SELECT oi.item_id, oi.order_id, oi.batch_id, p.produce_name,
                   oi.quantity, oi.unit_price, oi.subtotal
            FROM dbo.OrderItem oi
            INNER JOIN dbo.HarvestBatch hb ON oi.batch_id = hb.batch_id
            INNER JOIN dbo.Produce p ON hb.produce_id = p.produce_id
            ORDER BY oi.item_id DESC
        """
        return self._fetch_all(sql, (), self._map)

    def get_by_order(self, order_id: int, cursor: Any = None) -> List[OrderItem]:
        sql = """
            SELECT oi.item_id, oi.order_id, oi.batch_id, p.produce_name,
                   oi.quantity, oi.unit_price, oi.subtotal
            FROM dbo.OrderItem oi
            INNER JOIN dbo.HarvestBatch hb ON oi.batch_id = hb.batch_id
            INNER JOIN dbo.Produce p ON hb.produce_id = p.produce_id
            WHERE oi.order_id = ?
            ORDER BY oi.item_id
        """
        return self._fetch_all(sql, (order_id,), self._map, cursor=cursor)

    def update(self, item_id: int, quantity: float, unit_price: float, cursor: Any = None) -> Optional[OrderItem]:
        sql = """
            UPDATE dbo.OrderItem
            SET quantity = ?, unit_price = ?
            OUTPUT INSERTED.item_id, INSERTED.order_id, INSERTED.batch_id, CAST(NULL AS NVARCHAR(100)),
                   INSERTED.quantity, INSERTED.unit_price, INSERTED.subtotal
            WHERE item_id = ?
        """
        return self._fetch_one(sql, (quantity, unit_price, item_id), self._map, cursor=cursor)

    def delete(self, item_id: int, cursor: Any = None) -> bool:
        return self._execute_rowcount("DELETE FROM dbo.OrderItem WHERE item_id = ?", (item_id,), cursor=cursor) > 0


class DeliveryDAO(BaseSQLDAO, IDeliveryDAO):
    @staticmethod
    def _map(row: Any) -> Delivery:
        return Delivery(
            delivery_id=row[0],
            order_id=row[1],
            delivery_address=row[2],
            delivery_status=row[3] or "Pending",
            dispatch_date=row[4],
            delivered_date=row[5],
            transport_cost=float(row[6]) if row[6] is not None else None,
        )

    def create(self, delivery: Delivery, cursor: Any = None) -> Delivery:
        sql = """
            INSERT INTO dbo.Delivery (order_id, delivery_address, delivery_status, transport_cost)
            OUTPUT INSERTED.delivery_id, INSERTED.order_id, INSERTED.delivery_address,
                   INSERTED.delivery_status, INSERTED.dispatch_date,
                   INSERTED.delivered_date, INSERTED.transport_cost
            VALUES (?, ?, ?, ?)
        """
        return self._execute_returning_one(
            sql,
            (delivery.order_id, delivery.delivery_address, delivery.delivery_status, delivery.transport_cost),
            self._map,
            cursor=cursor,
        )

    def get_by_id(self, delivery_id: int) -> Optional[Delivery]:
        sql = """
            SELECT delivery_id, order_id, delivery_address, delivery_status,
                   dispatch_date, delivered_date, transport_cost
            FROM dbo.Delivery WHERE delivery_id = ?
        """
        return self._fetch_one(sql, (delivery_id,), self._map)

    def get_all(self) -> List[Delivery]:
        sql = """
            SELECT delivery_id, order_id, delivery_address, delivery_status,
                   dispatch_date, delivered_date, transport_cost
            FROM dbo.Delivery ORDER BY delivery_id DESC
        """
        return self._fetch_all(sql, (), self._map)

    def get_by_order(self, order_id: int) -> List[Delivery]:
        sql = """
            SELECT delivery_id, order_id, delivery_address, delivery_status,
                   dispatch_date, delivered_date, transport_cost
            FROM dbo.Delivery WHERE order_id = ? ORDER BY delivery_id DESC
        """
        return self._fetch_all(sql, (order_id,), self._map)

    def update(self, delivery_id: int, delivery: Delivery, cursor: Any = None) -> Optional[Delivery]:
        sql = """
            UPDATE dbo.Delivery
            SET delivery_address = ?, delivery_status = ?, dispatch_date = ?,
                delivered_date = ?, transport_cost = ?
            OUTPUT INSERTED.delivery_id, INSERTED.order_id, INSERTED.delivery_address,
                   INSERTED.delivery_status, INSERTED.dispatch_date,
                   INSERTED.delivered_date, INSERTED.transport_cost
            WHERE delivery_id = ?
        """
        return self._fetch_one(
            sql,
            (
                delivery.delivery_address,
                delivery.delivery_status,
                delivery.dispatch_date,
                delivery.delivered_date,
                delivery.transport_cost,
                delivery_id,
            ),
            self._map,
            cursor=cursor,
        )

    def delete(self, delivery_id: int, cursor: Any = None) -> bool:
        return self._execute_rowcount("DELETE FROM dbo.Delivery WHERE delivery_id = ?", (delivery_id,), cursor=cursor) > 0


class TraceabilityDAO(BaseSQLDAO, ITraceabilityDAO):
    @staticmethod
    def _map(row: Any) -> TraceabilityEvent:
        return TraceabilityEvent(
            trace_id=row[0],
            batch_id=row[1],
            produce_name=row[2],
            event_type=row[3],
            event_description=row[4],
            event_timestamp=row[5],
            location=row[6],
        )

    def create(self, event: TraceabilityEvent, cursor: Any = None) -> TraceabilityEvent:
        sql = """
            INSERT INTO dbo.Traceability (batch_id, event_type, event_description, event_timestamp, location)
            OUTPUT INSERTED.trace_id, INSERTED.batch_id, CAST(NULL AS NVARCHAR(100)),
                   INSERTED.event_type, INSERTED.event_description,
                   INSERTED.event_timestamp, INSERTED.location
            VALUES (?, ?, ?, COALESCE(?, SYSDATETIME()), ?)
        """
        return self._execute_returning_one(
            sql,
            (event.batch_id, event.event_type, event.event_description, event.event_timestamp, event.location),
            self._map,
            cursor=cursor,
        )

    def get_by_id(self, trace_id: int) -> Optional[TraceabilityEvent]:
        sql = """
            SELECT t.trace_id, t.batch_id, p.produce_name, t.event_type,
                   t.event_description, t.event_timestamp, t.location
            FROM dbo.Traceability t
            INNER JOIN dbo.HarvestBatch h ON t.batch_id = h.batch_id
            INNER JOIN dbo.Produce p ON h.produce_id = p.produce_id
            WHERE t.trace_id = ?
        """
        return self._fetch_one(sql, (trace_id,), self._map)

    def get_all(self) -> List[TraceabilityEvent]:
        sql = """
            SELECT t.trace_id, t.batch_id, p.produce_name, t.event_type,
                   t.event_description, t.event_timestamp, t.location
            FROM dbo.Traceability t
            INNER JOIN dbo.HarvestBatch h ON t.batch_id = h.batch_id
            INNER JOIN dbo.Produce p ON h.produce_id = p.produce_id
            ORDER BY t.event_timestamp DESC, t.trace_id DESC
        """
        return self._fetch_all(sql, (), self._map)

    def get_by_batch(self, batch_id: int) -> List[TraceabilityEvent]:
        sql = """
            SELECT t.trace_id, t.batch_id, p.produce_name, t.event_type,
                   t.event_description, t.event_timestamp, t.location
            FROM dbo.Traceability t
            INNER JOIN dbo.HarvestBatch h ON t.batch_id = h.batch_id
            INNER JOIN dbo.Produce p ON h.produce_id = p.produce_id
            WHERE t.batch_id = ?
            ORDER BY t.event_timestamp ASC, t.trace_id ASC
        """
        return self._fetch_all(sql, (batch_id,), self._map)

    def delete(self, trace_id: int, cursor: Any = None) -> bool:
        return self._execute_rowcount("DELETE FROM dbo.Traceability WHERE trace_id = ?", (trace_id,), cursor=cursor) > 0


class PriceRecommendationDAO(BaseSQLDAO, IPriceRecommendationDAO):
    @staticmethod
    def _map(row: Any) -> PriceRecommendation:
        return PriceRecommendation(
            recommendation_id=row[0],
            produce_id=row[1],
            produce_name=row[2],
            recommended_price=float(row[3]),
            prediction_date=row[4],
            model_version=row[5],
            recommendation_reason=row[6],
        )

    def create(self, rec: PriceRecommendation, cursor: Any = None) -> PriceRecommendation:
        sql = """
            INSERT INTO dbo.PriceRecommendation
                (produce_id, recommended_price, prediction_date, model_version, recommendation_reason)
            OUTPUT INSERTED.recommendation_id, INSERTED.produce_id, CAST(NULL AS NVARCHAR(100)),
                   INSERTED.recommended_price, INSERTED.prediction_date,
                   INSERTED.model_version, INSERTED.recommendation_reason
            VALUES (?, ?, SYSDATETIME(), ?, ?)
        """
        return self._execute_returning_one(
            sql,
            (rec.produce_id, rec.recommended_price, rec.model_version, rec.recommendation_reason),
            self._map,
            cursor=cursor,
        )

    def get_all(self) -> List[PriceRecommendation]:
        sql = """
            SELECT pr.recommendation_id, pr.produce_id, p.produce_name, pr.recommended_price,
                   pr.prediction_date, pr.model_version, pr.recommendation_reason
            FROM dbo.PriceRecommendation pr
            INNER JOIN dbo.Produce p ON pr.produce_id = p.produce_id
            ORDER BY pr.prediction_date DESC, pr.recommendation_id DESC
        """
        return self._fetch_all(sql, (), self._map)

    def get_by_produce(self, produce_id: int) -> List[PriceRecommendation]:
        sql = """
            SELECT pr.recommendation_id, pr.produce_id, p.produce_name, pr.recommended_price,
                   pr.prediction_date, pr.model_version, pr.recommendation_reason
            FROM dbo.PriceRecommendation pr
            INNER JOIN dbo.Produce p ON pr.produce_id = p.produce_id
            WHERE pr.produce_id = ?
            ORDER BY pr.prediction_date DESC, pr.recommendation_id DESC
        """
        return self._fetch_all(sql, (produce_id,), self._map)


class ReportDAO(BaseSQLDAO, IReportDAO):
    """Executes analytical R1-R3 reporting queries against AgroMarketDB views."""

    def get_r1_farmer_sales(self) -> List[Dict[str, Any]]:
        sql = """
            SELECT
                farmer_id,
                farmer_name,
                produce_count,
                batch_count,
                total_quantity_sold,
                total_revenue
            FROM dbo.vw_FarmerSalesPerformance
            ORDER BY total_revenue DESC, farmer_id
        """
        rows = self._fetch_dicts(sql)
        return [
            {
                "farmer_id": r["farmer_id"],
                "farmer_name": r["farmer_name"],
                "produce_count": int(r["produce_count"] or 0),
                "batch_count": int(r["batch_count"] or 0),
                "total_quantity_sold": float(r["total_quantity_sold"] or 0),
                "total_revenue": round(float(r["total_revenue"] or 0), 2),
            }
            for r in rows
        ]

    def get_r2_batch_inventory_risk(self) -> List[Dict[str, Any]]:
        sql = """
            SELECT
                batch_id,
                produce_name,
                farmer_name,
                batch_quantity,
                available_quantity,
                reserved_quantity,
                utilization_pct,
                expected_expiry_date,
                days_to_expiry,
                batch_status,
                risk_level
            FROM dbo.vw_BatchInventoryStatus
            ORDER BY
                CASE risk_level
                    WHEN N'HIGH' THEN 1
                    WHEN N'MEDIUM' THEN 2
                    ELSE 3
                END,
                batch_id DESC
        """
        rows = self._fetch_dicts(sql)
        return [
            {
                "batch_id": r["batch_id"],
                "produce_name": r["produce_name"],
                "farmer_name": r["farmer_name"],
                "batch_quantity": float(r["batch_quantity"] or 0),
                "available_quantity": float(r["available_quantity"] or 0),
                "reserved_quantity": float(r["reserved_quantity"] or 0),
                "utilization_pct": round(float(r["utilization_pct"] or 0), 2),
                "expected_expiry_date": (
                    r["expected_expiry_date"].isoformat() if r["expected_expiry_date"] else None
                ),
                "days_to_expiry": int(r["days_to_expiry"]) if r["days_to_expiry"] is not None else None,
                "batch_status": r["batch_status"],
                "risk_level": r["risk_level"],
            }
            for r in rows
        ]

    def get_r3_top_produce_demand(self) -> List[Dict[str, Any]]:
        sql = """
            SELECT
                demand_rank,
                produce_id,
                produce_name,
                category,
                order_lines_count,
                total_units_ordered,
                avg_unit_price,
                gross_sales_value
            FROM dbo.vw_TopProduceDemand
            ORDER BY demand_rank, produce_id
        """
        rows = self._fetch_dicts(sql)
        return [
            {
                "demand_rank": int(r["demand_rank"]),
                "produce_id": r["produce_id"],
                "produce_name": r["produce_name"],
                "category": r["category"] or "-",
                "order_lines_count": int(r["order_lines_count"] or 0),
                "total_units_ordered": float(r["total_units_ordered"] or 0),
                "avg_unit_price": round(float(r["avg_unit_price"] or 0), 2),
                "gross_sales_value": round(float(r["gross_sales_value"] or 0), 2),
            }
            for r in rows
        ]
