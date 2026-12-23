"""Dependency container holding all wired AgroMarket services."""

from dataclasses import dataclass

from logging_service.activity_log_service import ActivityLogService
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


@dataclass(frozen=True)
class ApplicationContext:
    """Composed service graph injected into CLI portals and the web server."""

    auth_service: AuthService
    farmer_service: FarmerService
    buyer_service: BuyerService
    produce_service: ProduceService
    batch_service: HarvestBatchService
    inventory_service: InventoryService
    order_service: OrderService
    delivery_service: DeliveryService
    traceability_service: TraceabilityService
    freshness_service: FreshnessAnalyticsService
    report_service: ReportService
    activity_log_service: ActivityLogService
    intelligence_service: IntelligenceService
