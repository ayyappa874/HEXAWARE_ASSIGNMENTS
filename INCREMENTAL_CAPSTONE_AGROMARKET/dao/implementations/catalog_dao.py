"""SQL Server DAO implementations for Produce, HarvestBatch, and Inventory."""

from typing import Any, List, Optional

from dao.implementations.base_dao import BaseSQLDAO
from dao.interfaces.dao_interfaces import IHarvestBatchDAO, IInventoryDAO, IProduceDAO
from entity.harvest_batch import HarvestBatch
from entity.inventory import Inventory
from entity.produce import Produce


class ProduceDAO(BaseSQLDAO, IProduceDAO):
    """Persists Produce catalog items in dbo.Produce."""

    @staticmethod
    def _map(row: Any) -> Produce:
        return Produce(
            produce_id=row[0],
            farmer_id=row[1],
            farmer_name=row[2],
            produce_name=row[3],
            category=row[4],
            unit=row[5],
            description=row[6],
            created_at=row[7],
        )

    def create(self, produce: Produce, cursor: Any = None) -> Produce:
        sql = """
            INSERT INTO dbo.Produce (farmer_id, produce_name, category, unit, description)
            OUTPUT INSERTED.produce_id, INSERTED.farmer_id, CAST(NULL AS NVARCHAR(100)),
                   INSERTED.produce_name, INSERTED.category, INSERTED.unit,
                   INSERTED.description, INSERTED.created_at
            VALUES (?, ?, ?, ?, ?)
        """
        return self._execute_returning_one(
            sql,
            (produce.farmer_id, produce.produce_name, produce.category, produce.unit, produce.description),
            self._map,
            cursor=cursor,
        )

    def get_by_id(self, produce_id: int) -> Optional[Produce]:
        sql = """
            SELECT p.produce_id, p.farmer_id, f.farmer_name, p.produce_name,
                   p.category, p.unit, p.description, p.created_at
            FROM dbo.Produce p
            INNER JOIN dbo.Farmer f ON p.farmer_id = f.farmer_id
            WHERE p.produce_id = ?
        """
        return self._fetch_one(sql, (produce_id,), self._map)

    def get_all(self) -> List[Produce]:
        sql = """
            SELECT p.produce_id, p.farmer_id, f.farmer_name, p.produce_name,
                   p.category, p.unit, p.description, p.created_at
            FROM dbo.Produce p
            INNER JOIN dbo.Farmer f ON p.farmer_id = f.farmer_id
            ORDER BY p.produce_id
        """
        return self._fetch_all(sql, (), self._map)

    def get_by_farmer(self, farmer_id: int) -> List[Produce]:
        sql = """
            SELECT p.produce_id, p.farmer_id, f.farmer_name, p.produce_name,
                   p.category, p.unit, p.description, p.created_at
            FROM dbo.Produce p
            INNER JOIN dbo.Farmer f ON p.farmer_id = f.farmer_id
            WHERE p.farmer_id = ?
            ORDER BY p.produce_id
        """
        return self._fetch_all(sql, (farmer_id,), self._map)

    def update(self, produce_id: int, produce: Produce, cursor: Any = None) -> Optional[Produce]:
        sql = """
            UPDATE dbo.Produce
            SET produce_name = ?, category = ?, unit = ?, description = ?
            OUTPUT INSERTED.produce_id, INSERTED.farmer_id, CAST(NULL AS NVARCHAR(100)),
                   INSERTED.produce_name, INSERTED.category, INSERTED.unit,
                   INSERTED.description, INSERTED.created_at
            WHERE produce_id = ?
        """
        return self._fetch_one(
            sql, (produce.produce_name, produce.category, produce.unit, produce.description, produce_id), self._map, cursor=cursor
        )

    def delete(self, produce_id: int, cursor: Any = None) -> bool:
        return self._execute_rowcount("DELETE FROM dbo.Produce WHERE produce_id = ?", (produce_id,), cursor=cursor) > 0


class HarvestBatchDAO(BaseSQLDAO, IHarvestBatchDAO):
    """Persists HarvestBatch records in dbo.HarvestBatch."""

    @staticmethod
    def _map(row: Any) -> HarvestBatch:
        return HarvestBatch(
            batch_id=row[0],
            produce_id=row[1],
            produce_name=row[2],
            harvest_date=row[3],
            quantity=float(row[4]),
            storage_temperature=float(row[5]) if row[5] is not None else None,
            expected_expiry_date=row[6],
            batch_status=row[7] or "Available",
            humidity=float(row[8]) if row[8] is not None else None,
            initial_quality=float(row[9]) if row[9] is not None else None,
        )

    def create(self, batch: HarvestBatch, cursor: Any = None) -> HarvestBatch:
        sql = """
            INSERT INTO dbo.HarvestBatch
                (produce_id, harvest_date, quantity, storage_temperature,
                 expected_expiry_date, batch_status, humidity, initial_quality)
            OUTPUT INSERTED.batch_id, INSERTED.produce_id, CAST(NULL AS NVARCHAR(100)),
                   INSERTED.harvest_date, INSERTED.quantity, INSERTED.storage_temperature,
                   INSERTED.expected_expiry_date, INSERTED.batch_status,
                   INSERTED.humidity, INSERTED.initial_quality
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """
        return self._execute_returning_one(
            sql,
            (
                batch.produce_id,
                batch.harvest_date,
                batch.quantity,
                batch.storage_temperature,
                batch.expected_expiry_date,
                batch.batch_status,
                batch.humidity,
                batch.initial_quality,
            ),
            self._map,
            cursor=cursor,
        )

    def get_by_id(self, batch_id: int, cursor: Any = None) -> Optional[HarvestBatch]:
        sql = """
            SELECT h.batch_id, h.produce_id, p.produce_name, h.harvest_date,
                   h.quantity, h.storage_temperature, h.expected_expiry_date,
                   h.batch_status, h.humidity, h.initial_quality
            FROM dbo.HarvestBatch h
            INNER JOIN dbo.Produce p ON h.produce_id = p.produce_id
            WHERE h.batch_id = ?
        """
        return self._fetch_one(sql, (batch_id,), self._map, cursor=cursor)

    def get_all(self) -> List[HarvestBatch]:
        sql = """
            SELECT h.batch_id, h.produce_id, p.produce_name, h.harvest_date,
                   h.quantity, h.storage_temperature, h.expected_expiry_date,
                   h.batch_status, h.humidity, h.initial_quality
            FROM dbo.HarvestBatch h
            INNER JOIN dbo.Produce p ON h.produce_id = p.produce_id
            ORDER BY h.batch_id DESC
        """
        return self._fetch_all(sql, (), self._map)

    def get_by_farmer(self, farmer_id: int) -> List[HarvestBatch]:
        sql = """
            SELECT h.batch_id, h.produce_id, p.produce_name, h.harvest_date,
                   h.quantity, h.storage_temperature, h.expected_expiry_date,
                   h.batch_status, h.humidity, h.initial_quality
            FROM dbo.HarvestBatch h
            INNER JOIN dbo.Produce p ON h.produce_id = p.produce_id
            WHERE p.farmer_id = ?
            ORDER BY h.batch_id DESC
        """
        return self._fetch_all(sql, (farmer_id,), self._map)

    def update(self, batch_id: int, batch: HarvestBatch, cursor: Any = None) -> Optional[HarvestBatch]:
        sql = """
            UPDATE dbo.HarvestBatch
            SET harvest_date = ?, quantity = ?, storage_temperature = ?,
                expected_expiry_date = ?, batch_status = ?, humidity = ?, initial_quality = ?
            OUTPUT INSERTED.batch_id, INSERTED.produce_id, CAST(NULL AS NVARCHAR(100)),
                   INSERTED.harvest_date, INSERTED.quantity, INSERTED.storage_temperature,
                   INSERTED.expected_expiry_date, INSERTED.batch_status,
                   INSERTED.humidity, INSERTED.initial_quality
            WHERE batch_id = ?
        """
        return self._fetch_one(
            sql,
            (
                batch.harvest_date,
                batch.quantity,
                batch.storage_temperature,
                batch.expected_expiry_date,
                batch.batch_status,
                batch.humidity,
                batch.initial_quality,
                batch_id,
            ),
            self._map,
            cursor=cursor,
        )

    def delete(self, batch_id: int, cursor: Any = None) -> bool:
        return self._execute_rowcount("DELETE FROM dbo.HarvestBatch WHERE batch_id = ?", (batch_id,), cursor=cursor) > 0


class InventoryDAO(BaseSQLDAO, IInventoryDAO):
    """Persists batch stock levels in dbo.Inventory with row-locking support."""

    @staticmethod
    def _map(row: Any) -> Inventory:
        return Inventory(
            inventory_id=row[0],
            batch_id=row[1],
            produce_id=row[2],
            produce_name=row[3],
            available_quantity=float(row[4]),
            reserved_quantity=float(row[5] or 0),
            last_updated=row[6],
        )

    def create(self, inventory: Inventory, cursor: Any = None) -> Inventory:
        sql = """
            INSERT INTO dbo.Inventory (batch_id, available_quantity, reserved_quantity, last_updated)
            OUTPUT INSERTED.inventory_id, INSERTED.batch_id, CAST(NULL AS INT), CAST(NULL AS NVARCHAR(100)),
                   INSERTED.available_quantity, INSERTED.reserved_quantity, INSERTED.last_updated
            VALUES (?, ?, ?, SYSDATETIME())
        """
        return self._execute_returning_one(
            sql, (inventory.batch_id, inventory.available_quantity, inventory.reserved_quantity), self._map, cursor=cursor
        )

    def get_by_id(self, inventory_id: int) -> Optional[Inventory]:
        sql = """
            SELECT i.inventory_id, i.batch_id, h.produce_id, p.produce_name,
                   i.available_quantity, i.reserved_quantity, i.last_updated
            FROM dbo.Inventory i
            INNER JOIN dbo.HarvestBatch h ON i.batch_id = h.batch_id
            INNER JOIN dbo.Produce p ON h.produce_id = p.produce_id
            WHERE i.inventory_id = ?
        """
        return self._fetch_one(sql, (inventory_id,), self._map)

    def get_by_batch_id(
        self, batch_id: int, cursor: Any = None, for_update: bool = False
    ) -> Optional[Inventory]:
        lock_hint = "WITH (UPDLOCK, HOLDLOCK)" if for_update else ""
        sql = f"""
            SELECT i.inventory_id, i.batch_id, h.produce_id, p.produce_name,
                   i.available_quantity, i.reserved_quantity, i.last_updated
            FROM dbo.Inventory i {lock_hint}
            INNER JOIN dbo.HarvestBatch h ON i.batch_id = h.batch_id
            INNER JOIN dbo.Produce p ON h.produce_id = p.produce_id
            WHERE i.batch_id = ?
        """
        return self._fetch_one(sql, (batch_id,), self._map, cursor=cursor)

    def get_all(self) -> List[Inventory]:
        sql = """
            SELECT i.inventory_id, i.batch_id, h.produce_id, p.produce_name,
                   i.available_quantity, i.reserved_quantity, i.last_updated
            FROM dbo.Inventory i
            INNER JOIN dbo.HarvestBatch h ON i.batch_id = h.batch_id
            INNER JOIN dbo.Produce p ON h.produce_id = p.produce_id
            ORDER BY i.inventory_id DESC
        """
        return self._fetch_all(sql, (), self._map)

    def update(
        self, inventory_id: int, available_quantity: float, reserved_quantity: float, cursor: Any = None
    ) -> Optional[Inventory]:
        sql = """
            UPDATE dbo.Inventory
            SET available_quantity = ?, reserved_quantity = ?, last_updated = SYSDATETIME()
            OUTPUT INSERTED.inventory_id, INSERTED.batch_id, CAST(NULL AS INT), CAST(NULL AS NVARCHAR(100)),
                   INSERTED.available_quantity, INSERTED.reserved_quantity, INSERTED.last_updated
            WHERE inventory_id = ?
        """
        return self._fetch_one(sql, (available_quantity, reserved_quantity, inventory_id), self._map, cursor=cursor)

    def reserve_stock(self, batch_id: int, quantity: float, cursor: Any = None) -> bool:
        sql = """
            UPDATE dbo.Inventory
            SET available_quantity = available_quantity - ?,
                reserved_quantity = ISNULL(reserved_quantity, 0) + ?,
                last_updated = SYSDATETIME()
            WHERE batch_id = ? AND available_quantity >= ?
        """
        return self._execute_rowcount(sql, (quantity, quantity, batch_id, quantity), cursor=cursor) > 0

    def release_stock(self, batch_id: int, quantity: float, cursor: Any = None) -> bool:
        sql = """
            UPDATE dbo.Inventory
            SET available_quantity = available_quantity + ?,
                reserved_quantity = ISNULL(reserved_quantity, 0) - ?,
                last_updated = SYSDATETIME()
            WHERE batch_id = ? AND ISNULL(reserved_quantity, 0) >= ?
        """
        return self._execute_rowcount(sql, (quantity, quantity, batch_id, quantity), cursor=cursor) > 0

    def deduct_reserved_stock(self, batch_id: int, quantity: float, cursor: Any = None) -> bool:
        sql = """
            UPDATE dbo.Inventory
            SET reserved_quantity = ISNULL(reserved_quantity, 0) - ?,
                last_updated = SYSDATETIME()
            WHERE batch_id = ? AND ISNULL(reserved_quantity, 0) >= ?
        """
        return self._execute_rowcount(sql, (quantity, batch_id, quantity), cursor=cursor) > 0
