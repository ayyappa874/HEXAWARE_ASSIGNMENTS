# System Architecture Diagram – Skill-Gap and Upskilling Learning Platform

This diagram reflects the implemented layered architecture and dependency flow across the codebase.

## Layered System Architecture

```mermaid
flowchart TD
    Entry["run.py (Composition Root)"] --> Main["main/ (SkillGapCLIApp, Portals & Menus)"]
    Main --> Reports["reports/ (report_formatter.py)"]
    Main --> Service["service/ (Interfaces & Concrete Services)"]
    Service --> Security["util/security.py (PBKDF2 Auth & RBAC)"]
    Service --> Validators["util/validators.py & util/constants.py"]
    Service --> Exceptions["exception/ (Custom Domain Exceptions)"]
    Service --> Entities["entity/ (8 OOP Domain Entities)"]
    Service --> DAO["dao/ (Interfaces & Concrete SQL DAOs)"]
    Service --> Audit["logging_service/ (ActivityLogService & ActivityLogger)"]

    DAO --> DBMgr["util/db_connection.py (SQLServerConnectionManager)"]
    DBMgr --> SQL[("Microsoft SQL Server: SkillGapDB / SkillGapDB_Test")]

    Audit --> MongoMgr["util/mongo_connection.py (MongoConnectionManager)"]
    MongoMgr --> Mongo[("MongoDB: SkillGapAuditDB / SkillGapAuditDB_Test")]
```

## Layer Responsibilities

1. **`main/` & `reports/` (Presentation Layer):** Handles login, menu navigation (`EmployeePortalMenu`, `ManagerPortalMenu`, `AdminPortalMenu`, `ReportsMenu`, `ActivityLogMenu`), CLI input validation, user-friendly exception messages, and ASCII table formatting. Contains zero SQL or business logic.
2. **`service/` (Business Layer):** Enforces FR1–FR5, BR1–BR4, service-layer RBAC (`require_role` and manager team scoping), `SERIALIZABLE` transaction boundaries, and post-commit audit logging.
3. **`dao/` (Persistence Layer):** Parameterized `pyodbc` SQL queries, `OUTPUT INSERTED.*`, SQL joins, reporting views, and `BaseSQLDAO` (`dao/implementations/base_dao.py`) for shared query/error handling.
4. **`entity/` (Domain Model):** Pure OOP representations of all 8 database tables with `@property` validation and no SQL imports.
5. **`logging_service/` (Audit Layer):** Records BSON UTC documents in `SkillGapAuditDB.activity_logs`, supports search/filter/aggregation, strips secret keys, and raises explicit errors if MongoDB is unreachable.
6. **`util/` & `exception/` (Cross-Cutting Core):** Environment configuration, connection managers, validators, PBKDF2-SHA256 hashing, and the `SkillGapPlatformError` exception hierarchy.
