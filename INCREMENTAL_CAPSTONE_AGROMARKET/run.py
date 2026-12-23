"""Application entry point wiring dependencies and starting the console UI."""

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
    UserDAO,
)
from exception import AgroMarketPlatformError
from logging_service import ActivityLogService, ActivityLogger
from main import AgroMarketCLIApp, ApplicationContext
from service import (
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
from util.config import DatabaseConfig
from util.db_connection import SQLServerConnectionManager
from util.mongo_connection import MongoConnectionManager


def build_application_context(use_test_db: bool = False) -> ApplicationContext:
    """Compose DAOs, MongoDB audit logger, and services via dependency injection."""
    config = DatabaseConfig.from_env(use_test_db=use_test_db)
    sql_manager = SQLServerConnectionManager(config)
    mongo_manager = MongoConnectionManager(config)

    mongo_manager.ensure_indexes()

    user_dao = UserDAO(sql_manager)
    farmer_dao = FarmerDAO(sql_manager)
    buyer_dao = BuyerDAO(sql_manager)
    produce_dao = ProduceDAO(sql_manager)
    batch_dao = HarvestBatchDAO(sql_manager)
    inventory_dao = InventoryDAO(sql_manager)
    order_dao = OrderDAO(sql_manager)
    order_item_dao = OrderItemDAO(sql_manager)
    delivery_dao = DeliveryDAO(sql_manager)
    trace_dao = TraceabilityDAO(sql_manager)
    price_dao = PriceRecommendationDAO(sql_manager)
    report_dao = ReportDAO(sql_manager)

    activity_logger = ActivityLogger(mongo_manager=mongo_manager)
    activity_log_service = ActivityLogService(activity_logger)

    return ApplicationContext(
        auth_service=AuthService(user_dao, farmer_dao, buyer_dao, activity_log_service, db_manager=sql_manager),
        farmer_service=FarmerService(farmer_dao, activity_log_service),
        buyer_service=BuyerService(buyer_dao, activity_log_service),
        produce_service=ProduceService(produce_dao, farmer_dao, activity_log_service),
        batch_service=HarvestBatchService(batch_dao, produce_dao, inventory_dao, activity_log_service, db_manager=sql_manager),
        inventory_service=InventoryService(inventory_dao, batch_dao, activity_log_service),
        order_service=OrderService(order_dao, order_item_dao, inventory_dao, buyer_dao, activity_log_service, db_manager=sql_manager),
        delivery_service=DeliveryService(delivery_dao, order_dao, activity_log_service),
        traceability_service=TraceabilityService(trace_dao, batch_dao, activity_log_service),
        freshness_service=FreshnessAnalyticsService(batch_dao, produce_dao, price_dao, activity_log_service),
        report_service=ReportService(report_dao),
        activity_log_service=activity_log_service,
        intelligence_service=IntelligenceService(
            batch_dao, inventory_dao, produce_dao, report_dao, activity_log_service
        ),
    )


def main() -> None:
    """Initialize application wiring and run the interactive console loop."""
    try:
        context = build_application_context()
        app = AgroMarketCLIApp(context)
        app.run()
    except AgroMarketPlatformError as exc:
        print(f"Startup failed: {exc}")


if __name__ == "__main__":
    main()
