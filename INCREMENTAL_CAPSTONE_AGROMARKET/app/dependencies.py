"""FastAPI dependency providers connecting REST routes to the shared DAO/service layer."""

from functools import lru_cache

from dao import (
    BuyerDAO,
    DeliveryDAO,
    FarmerDAO,
    HarvestBatchDAO,
    InventoryDAO,
    OrderDAO,
    OrderItemDAO,
    PriceRecommendationDAO,
    ProduceDAO,
    ReportDAO,
    TraceabilityDAO,
)
from util.config import DatabaseConfig
from util.db_connection import SQLServerConnectionManager


@lru_cache(maxsize=1)
def get_db_config() -> DatabaseConfig:
    return DatabaseConfig.from_env()


@lru_cache(maxsize=1)
def get_sql_manager() -> SQLServerConnectionManager:
    return SQLServerConnectionManager(get_db_config())


def get_farmer_dao() -> FarmerDAO:
    return FarmerDAO(get_sql_manager())


def get_buyer_dao() -> BuyerDAO:
    return BuyerDAO(get_sql_manager())


def get_produce_dao() -> ProduceDAO:
    return ProduceDAO(get_sql_manager())


def get_batch_dao() -> HarvestBatchDAO:
    return HarvestBatchDAO(get_sql_manager())


def get_inventory_dao() -> InventoryDAO:
    return InventoryDAO(get_sql_manager())


def get_order_dao() -> OrderDAO:
    return OrderDAO(get_sql_manager())


def get_order_item_dao() -> OrderItemDAO:
    return OrderItemDAO(get_sql_manager())


def get_delivery_dao() -> DeliveryDAO:
    return DeliveryDAO(get_sql_manager())


def get_trace_dao() -> TraceabilityDAO:
    return TraceabilityDAO(get_sql_manager())


def get_price_dao() -> PriceRecommendationDAO:
    return PriceRecommendationDAO(get_sql_manager())


def get_report_dao() -> ReportDAO:
    return ReportDAO(get_sql_manager())
