"""Domain services for Farmers, Buyers, Produce, Harvest Batches, and Inventory."""

from datetime import date
from typing import List, Optional

from dao.interfaces.dao_interfaces import (
    IBuyerDAO,
    IFarmerDAO,
    IHarvestBatchDAO,
    IInventoryDAO,
    IProduceDAO,
)
from entity.app_user import AppUser
from entity.buyer import Buyer
from entity.farmer import Farmer
from entity.harvest_batch import HarvestBatch
from entity.inventory import Inventory
from entity.produce import Produce
from exception.domain_exceptions import (
    AuthorizationException,
    BusinessRuleException,
    NotFoundException,
    ValidationException,
)
from logging_service.activity_log_service import ActivityLogService
from util.constants import (
    BATCH_AVAILABLE,
    OP_BATCH_CREATED,
    OP_BATCH_UPDATED,
    OP_BUYER_CREATED,
    OP_BUYER_DELETED,
    OP_BUYER_UPDATED,
    OP_FARMER_CREATED,
    OP_FARMER_DELETED,
    OP_FARMER_UPDATED,
    OP_INVENTORY_CREATED,
    OP_INVENTORY_UPDATED,
    OP_PRODUCE_CREATED,
    OP_PRODUCE_DELETED,
    OP_PRODUCE_UPDATED,
    ROLE_BUYER,
    ROLE_FARMER,
    ROLE_MARKET_ADMIN,
)
from util.security import require_role


class FarmerService:
    def __init__(self, farmer_dao: IFarmerDAO, activity_log_service: ActivityLogService) -> None:
        self._farmer_dao = farmer_dao
        self._audit = activity_log_service

    def register_farmer(
        self, actor: AppUser, farmer_name: str, phone: str, email: Optional[str] = None, address: Optional[str] = None
    ) -> Farmer:
        require_role(actor.user_role, {ROLE_MARKET_ADMIN}, "register farmers")
        created = self._farmer_dao.create(
            Farmer(farmer_name=farmer_name, phone=phone, email=email, address=address)
        )
        self._audit.record(
            OP_FARMER_CREATED,
            f"FRM-{created.farmer_id}",
            actor.user_code,
            {"farmer_name": created.farmer_name, "phone": created.phone},
        )
        return created

    def list_farmers(self) -> List[Farmer]:
        return self._farmer_dao.get_all()

    def get_farmer(self, farmer_id: int) -> Farmer:
        farmer = self._farmer_dao.get_by_id(farmer_id)
        if farmer is None:
            raise NotFoundException(f"Farmer ID {farmer_id} not found.")
        return farmer

    def update_farmer(
        self,
        actor: AppUser,
        farmer_id: int,
        farmer_name: str,
        phone: str,
        email: Optional[str] = None,
        address: Optional[str] = None,
    ) -> Farmer:
        require_role(actor.user_role, {ROLE_MARKET_ADMIN, ROLE_FARMER}, "update farmer profile")
        if actor.user_role == ROLE_FARMER and actor.linked_farmer_id != farmer_id:
            raise AuthorizationException("Farmers may only update their own profile.")
        updated = self._farmer_dao.update(
            farmer_id, Farmer(farmer_name=farmer_name, phone=phone, email=email, address=address)
        )
        if updated is None:
            raise NotFoundException(f"Farmer ID {farmer_id} not found.")
        self._audit.record(OP_FARMER_UPDATED, f"FRM-{farmer_id}", actor.user_code, {"farmer_name": updated.farmer_name})
        return updated

    def delete_farmer(self, actor: AppUser, farmer_id: int) -> bool:
        require_role(actor.user_role, {ROLE_MARKET_ADMIN}, "delete farmers")
        if not self._farmer_dao.delete(farmer_id):
            raise NotFoundException(f"Farmer ID {farmer_id} not found.")
        self._audit.record(OP_FARMER_DELETED, f"FRM-{farmer_id}", actor.user_code)
        return True


class BuyerService:
    def __init__(self, buyer_dao: IBuyerDAO, activity_log_service: ActivityLogService) -> None:
        self._buyer_dao = buyer_dao
        self._audit = activity_log_service

    def register_buyer(
        self, actor: AppUser, buyer_name: str, phone: str, email: Optional[str] = None, address: Optional[str] = None
    ) -> Buyer:
        require_role(actor.user_role, {ROLE_MARKET_ADMIN}, "register buyers")
        created = self._buyer_dao.create(
            Buyer(buyer_name=buyer_name, phone=phone, email=email, address=address)
        )
        self._audit.record(
            OP_BUYER_CREATED,
            f"BUY-{created.buyer_id}",
            actor.user_code,
            {"buyer_name": created.buyer_name, "phone": created.phone},
        )
        return created

    def list_buyers(self) -> List[Buyer]:
        return self._buyer_dao.get_all()

    def get_buyer(self, buyer_id: int) -> Buyer:
        buyer = self._buyer_dao.get_by_id(buyer_id)
        if buyer is None:
            raise NotFoundException(f"Buyer ID {buyer_id} not found.")
        return buyer

    def update_buyer(
        self,
        actor: AppUser,
        buyer_id: int,
        buyer_name: str,
        phone: str,
        email: Optional[str] = None,
        address: Optional[str] = None,
    ) -> Buyer:
        require_role(actor.user_role, {ROLE_MARKET_ADMIN, ROLE_BUYER}, "update buyer profile")
        if actor.user_role == ROLE_BUYER and actor.linked_buyer_id != buyer_id:
            raise AuthorizationException("Buyers may only update their own profile.")
        updated = self._buyer_dao.update(
            buyer_id, Buyer(buyer_name=buyer_name, phone=phone, email=email, address=address)
        )
        if updated is None:
            raise NotFoundException(f"Buyer ID {buyer_id} not found.")
        self._audit.record(OP_BUYER_UPDATED, f"BUY-{buyer_id}", actor.user_code, {"buyer_name": updated.buyer_name})
        return updated

    def delete_buyer(self, actor: AppUser, buyer_id: int) -> bool:
        require_role(actor.user_role, {ROLE_MARKET_ADMIN}, "delete buyers")
        if not self._buyer_dao.delete(buyer_id):
            raise NotFoundException(f"Buyer ID {buyer_id} not found.")
        self._audit.record(OP_BUYER_DELETED, f"BUY-{buyer_id}", actor.user_code)
        return True


class ProduceService:
    def __init__(
        self,
        produce_dao: IProduceDAO,
        farmer_dao: IFarmerDAO,
        activity_log_service: ActivityLogService,
    ) -> None:
        self._produce_dao = produce_dao
        self._farmer_dao = farmer_dao
        self._audit = activity_log_service

    def add_produce(
        self,
        actor: AppUser,
        farmer_id: int,
        produce_name: str,
        unit: str,
        category: Optional[str] = None,
        description: Optional[str] = None,
    ) -> Produce:
        require_role(actor.user_role, {ROLE_MARKET_ADMIN, ROLE_FARMER}, "add produce")
        if actor.user_role == ROLE_FARMER and actor.linked_farmer_id != farmer_id:
            raise AuthorizationException("Farmers may only add produce under their own farmer ID.")
        if self._farmer_dao.get_by_id(farmer_id) is None:
            raise NotFoundException(f"Farmer ID {farmer_id} not found.")

        created = self._produce_dao.create(
            Produce(
                farmer_id=farmer_id,
                produce_name=produce_name,
                category=category,
                unit=unit,
                description=description,
            )
        )
        self._audit.record(
            OP_PRODUCE_CREATED,
            f"PRD-{created.produce_id}",
            actor.user_code,
            {"farmer_id": farmer_id, "produce_name": created.produce_name, "unit": created.unit},
        )
        return created

    def list_produce(self, farmer_id: Optional[int] = None) -> List[Produce]:
        if farmer_id is not None:
            return self._produce_dao.get_by_farmer(farmer_id)
        return self._produce_dao.get_all()

    def get_produce(self, produce_id: int) -> Produce:
        produce = self._produce_dao.get_by_id(produce_id)
        if produce is None:
            raise NotFoundException(f"Produce ID {produce_id} not found.")
        return produce

    def update_produce(
        self,
        actor: AppUser,
        produce_id: int,
        produce_name: str,
        unit: str,
        category: Optional[str] = None,
        description: Optional[str] = None,
    ) -> Produce:
        require_role(actor.user_role, {ROLE_MARKET_ADMIN, ROLE_FARMER}, "update produce")
        existing = self.get_produce(produce_id)
        if actor.user_role == ROLE_FARMER and actor.linked_farmer_id != existing.farmer_id:
            raise AuthorizationException("Farmers may only update their own produce.")
        updated = self._produce_dao.update(
            produce_id,
            Produce(
                farmer_id=existing.farmer_id,
                produce_name=produce_name,
                category=category,
                unit=unit,
                description=description,
            ),
        )
        assert updated is not None
        self._audit.record(OP_PRODUCE_UPDATED, f"PRD-{produce_id}", actor.user_code, {"produce_name": updated.produce_name})
        return updated

    def delete_produce(self, actor: AppUser, produce_id: int) -> bool:
        require_role(actor.user_role, {ROLE_MARKET_ADMIN}, "delete produce")
        if not self._produce_dao.delete(produce_id):
            raise NotFoundException(f"Produce ID {produce_id} not found.")
        self._audit.record(OP_PRODUCE_DELETED, f"PRD-{produce_id}", actor.user_code)
        return True


class HarvestBatchService:
    def __init__(
        self,
        batch_dao: IHarvestBatchDAO,
        produce_dao: IProduceDAO,
        inventory_dao: IInventoryDAO,
        activity_log_service: ActivityLogService,
        db_manager: Optional[object] = None,
    ) -> None:
        self._batch_dao = batch_dao
        self._produce_dao = produce_dao
        self._inventory_dao = inventory_dao
        self._audit = activity_log_service
        self._db_manager = db_manager

    def create_batch(
        self,
        actor: AppUser,
        produce_id: int,
        harvest_date: date,
        quantity: float,
        storage_temperature: Optional[float] = None,
        expected_expiry_date: Optional[date] = None,
        humidity: Optional[float] = None,
        initial_quality: Optional[float] = None,
        batch_status: str = BATCH_AVAILABLE,
        auto_create_inventory: bool = True,
    ) -> HarvestBatch:
        require_role(actor.user_role, {ROLE_MARKET_ADMIN, ROLE_FARMER}, "create harvest batch")
        produce = self._produce_dao.get_by_id(produce_id)
        if produce is None:
            raise NotFoundException(f"Produce ID {produce_id} not found.")
        if actor.user_role == ROLE_FARMER and actor.linked_farmer_id != produce.farmer_id:
            raise AuthorizationException("Farmers may only create batches for their own produce.")
        if harvest_date > date.today():
            raise ValidationException("Harvest date cannot be in the future.")
        if expected_expiry_date is not None and expected_expiry_date < harvest_date:
            raise ValidationException("Expected expiry date cannot precede harvest date.")

        batch = HarvestBatch(
            produce_id=produce_id,
            harvest_date=harvest_date,
            quantity=quantity,
            storage_temperature=storage_temperature,
            expected_expiry_date=expected_expiry_date,
            batch_status=batch_status,
            humidity=humidity,
            initial_quality=initial_quality,
        )

        if self._db_manager is not None and hasattr(self._db_manager, "transaction"):
            with self._db_manager.transaction() as (_, cur):
                created = self._batch_dao.create(batch, cursor=cur)
                if auto_create_inventory and created.batch_id is not None:
                    self._inventory_dao.create(
                        Inventory(batch_id=created.batch_id, available_quantity=quantity, reserved_quantity=0.0),
                        cursor=cur,
                    )
        else:
            created = self._batch_dao.create(batch)
            if auto_create_inventory and created.batch_id is not None:
                self._inventory_dao.create(
                    Inventory(batch_id=created.batch_id, available_quantity=quantity, reserved_quantity=0.0)
                )

        self._audit.record(
            OP_BATCH_CREATED,
            f"BAT-{created.batch_id}",
            actor.user_code,
            {"produce_id": produce_id, "quantity": quantity, "auto_inventory": auto_create_inventory},
        )
        return created

    def list_batches(self, farmer_id: Optional[int] = None) -> List[HarvestBatch]:
        if farmer_id is not None:
            return self._batch_dao.get_by_farmer(farmer_id)
        return self._batch_dao.get_all()

    def get_batch(self, batch_id: int) -> HarvestBatch:
        batch = self._batch_dao.get_by_id(batch_id)
        if batch is None:
            raise NotFoundException(f"Harvest batch ID {batch_id} not found.")
        return batch

    def update_batch_status(self, actor: AppUser, batch_id: int, batch_status: str) -> HarvestBatch:
        require_role(actor.user_role, {ROLE_MARKET_ADMIN, ROLE_FARMER}, "update batch status")
        existing = self.get_batch(batch_id)
        updated_model = HarvestBatch(
            produce_id=existing.produce_id,
            harvest_date=existing.harvest_date,
            quantity=existing.quantity,
            storage_temperature=existing.storage_temperature,
            expected_expiry_date=existing.expected_expiry_date,
            batch_status=batch_status,
            humidity=existing.humidity,
            initial_quality=existing.initial_quality,
        )
        updated = self._batch_dao.update(batch_id, updated_model)
        assert updated is not None
        self._audit.record(OP_BATCH_UPDATED, f"BAT-{batch_id}", actor.user_code, {"batch_status": batch_status})
        return updated


class InventoryService:
    def __init__(
        self,
        inventory_dao: IInventoryDAO,
        batch_dao: IHarvestBatchDAO,
        activity_log_service: ActivityLogService,
    ) -> None:
        self._inventory_dao = inventory_dao
        self._batch_dao = batch_dao
        self._audit = activity_log_service

    def add_inventory(
        self, actor: AppUser, batch_id: int, available_quantity: float, reserved_quantity: float = 0.0
    ) -> Inventory:
        require_role(actor.user_role, {ROLE_MARKET_ADMIN, ROLE_FARMER}, "add inventory")
        if self._batch_dao.get_by_id(batch_id) is None:
            raise NotFoundException(f"Harvest batch ID {batch_id} not found.")
        if self._inventory_dao.get_by_batch_id(batch_id) is not None:
            raise BusinessRuleException(f"Inventory record already exists for batch ID {batch_id}.")
        created = self._inventory_dao.create(
            Inventory(batch_id=batch_id, available_quantity=available_quantity, reserved_quantity=reserved_quantity)
        )
        self._audit.record(
            OP_INVENTORY_CREATED,
            f"INV-{created.inventory_id}",
            actor.user_code,
            {"batch_id": batch_id, "available_quantity": available_quantity},
        )
        return created

    def list_inventory(self) -> List[Inventory]:
        return self._inventory_dao.get_all()

    def update_inventory(
        self, actor: AppUser, inventory_id: int, available_quantity: float, reserved_quantity: float = 0.0
    ) -> Inventory:
        require_role(actor.user_role, {ROLE_MARKET_ADMIN, ROLE_FARMER}, "update inventory")
        existing = self._inventory_dao.get_by_id(inventory_id)
        if existing is None:
            raise NotFoundException(f"Inventory ID {inventory_id} not found.")
        updated = self._inventory_dao.update(inventory_id, available_quantity, reserved_quantity)
        assert updated is not None
        self._audit.record(
            OP_INVENTORY_UPDATED,
            f"INV-{inventory_id}",
            actor.user_code,
            {"available_quantity": available_quantity, "reserved_quantity": reserved_quantity},
        )
        return updated
