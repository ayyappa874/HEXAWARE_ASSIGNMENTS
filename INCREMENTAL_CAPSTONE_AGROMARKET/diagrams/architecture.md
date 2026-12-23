# System Architecture Diagram – AgroMarket Intelligence

```mermaid
flowchart TD
    CLI["run.py -> main/ (Role-Based CLI Portals)"] --> Service["service/ (Business Logic & RBAC)"]
    Web["web_app.py -> web/ (HTTP Dashboard & UI)"] --> Service
    FastAPI["app/main.py (FastAPI REST API)"] --> ML["app/ai/ (RandomForest Freshness Model)"]
    Service --> ML
    Service --> Reports["reports/ (ASCII Table Formatters)"]
    Service --> Security["util/security.py (PBKDF2-SHA256 & RBAC)"]
    Service --> Validators["util/validators.py & util/constants.py"]
    Service --> Exceptions["exception/ (Custom Domain Exceptions)"]
    Service --> Entities["entity/ (11 OOP Domain Entities)"]
    Service --> DAO["dao/ (Interfaces & Concrete SQL DAOs)"]
    Service --> Audit["logging_service/ (ActivityLogService)"]

    DAO --> DBMgr["util/db_connection.py (SQLServerConnectionManager)"]
    DBMgr --> SQL[("Microsoft SQL Server: AgroMarketDB")]

    Audit --> MongoMgr["util/mongo_connection.py (MongoConnectionManager)"]
    MongoMgr --> Mongo[("MongoDB: AgroMarketAuditDB")]
```

## Layer Responsibilities

1. **Presentation (`main/`, `web/`, `reports/`, `app/routes/`):** CLI portals, local web dashboard, ASCII reports, and existing FastAPI REST API endpoints.
2. **Service (`service/`):** Enforces RBAC, order/delivery lifecycle transitions, `SERIALIZABLE` stock reservation transactions, AI freshness + dynamic pricing logic, and post-commit audit logging.
3. **DAO (`dao/`):** Parameterized `pyodbc` queries extending `BaseSQLDAO`, `OUTPUT INSERTED.*`, row-locking (`UPDLOCK, HOLDLOCK`), and reporting views.
4. **Domain Model (`entity/`):** 11 pure OOP entities with `@property` validation and zero SQL imports.
5. **Audit Layer (`logging_service/`):** BSON UTC audit events in `AgroMarketAuditDB.activity_logs`, credential sanitization, indexed queries, and `$group` aggregation.
6. **AI Intelligence (`app/ai/`):** Trained scikit-learn `RandomForestRegressor` predicting remaining shelf life days and freshness classification.
