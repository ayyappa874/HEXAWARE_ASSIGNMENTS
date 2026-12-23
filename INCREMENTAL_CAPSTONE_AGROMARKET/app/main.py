"""FastAPI application entry point with unified exception handling, ML intelligence, and QR passport."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.routes.buyer_routes import router as buyer_router
from app.routes.database_routes import router as database_router
from app.routes.delivery_routes import router as delivery_router
from app.routes.farmer_routes import router as farmer_router
from app.routes.freshness_routes import router as freshness_router
from app.routes.harvest_batch_routes import router as harvest_batch_router
from app.routes.intelligence_routes import router as intelligence_router
from app.routes.inventory_routes import router as inventory_router
from app.routes.order_item_routes import router as order_item_router
from app.routes.order_routes import router as order_router
from app.routes.produce_routes import router as produce_router
from app.routes.traceability_routes import router as traceability_router
from exception.base_exception import AgroMarketPlatformError
from exception.domain_exceptions import (
    AuthorizationException,
    BusinessRuleException,
    NotFoundException,
    ValidationException,
)

app = FastAPI(
    title="AgroMarket Intelligence",
    description="AI-powered agricultural marketplace with FEFO allocation, demand optimization, QR traceability, and tamper-evident audit trails.",
    version="2.0.0",
)


@app.exception_handler(AgroMarketPlatformError)
async def platform_exception_handler(request: Request, exc: AgroMarketPlatformError):
    """Return structured RFC-7807-style JSON errors for domain exceptions."""
    if isinstance(exc, AuthorizationException):
        status = 403
    elif isinstance(exc, NotFoundException):
        status = 404
    elif isinstance(exc, ValidationException):
        status = 400
    elif isinstance(exc, BusinessRuleException):
        status = 409
    else:
        status = 500
    return JSONResponse(
        status_code=status,
        content={
            "type": f"https://agromarket.local/errors/{exc.error_code.lower()}",
            "title": exc.__class__.__name__,
            "status": status,
            "detail": exc.message,
            "code": exc.error_code,
            "instance": str(request.url.path),
        },
    )


# Register API routers
app.include_router(intelligence_router)
app.include_router(database_router)
app.include_router(farmer_router)
app.include_router(buyer_router)
app.include_router(produce_router)
app.include_router(harvest_batch_router)
app.include_router(inventory_router)
app.include_router(order_router)
app.include_router(order_item_router)
app.include_router(delivery_router)
app.include_router(traceability_router)
app.include_router(freshness_router)


@app.get("/")
def home():
    return {
        "message": "Welcome to AgroMarket Intelligence v2.0!",
        "status": "Backend is running",
        "docs": "/docs",
        "readiness": "/health/ready",
        "model_metrics": "/api/model/metrics",
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}
