# AgroMarket Intelligence Platform

**Capstone Project | Python 3 + Microsoft SQL Server + MongoDB + FastAPI + AI Freshness ML**

---

## 1. Project Overview
**AgroMarket Intelligence** is an AI-powered agricultural marketplace platform structured around a strict layered architecture (`main`/`web` → `service` → `dao` → **SQL Server**, `service` → `logging_service` → **MongoDB**, and `service` → `app/ai` → **scikit-learn Freshness Model**).

It preserves the existing **FastAPI REST API** (`app/main.py`) and adds:
- Role-based **CLI Portals** (`run.py`) for **Farmer**, **Buyer**, and **Market Admin**
- Local **Web Visualization Dashboard** (`web_app.py`) with KPIs, ML freshness predictor, dynamic pricing, inventory/order/traceability tables, R1–R3 charts, and MongoDB audit viewer
- **11 pure OOP domain entities** (`entity/`) with `@property` validation
- **ABC DAO interfaces & SQL Server implementations** (`dao/`) extending `BaseSQLDAO`
- **Atomic `SERIALIZABLE` transactions** for order-item stock reservation, cancellation, and delivery completion
- **MongoDB audit logging** (`AgroMarketAuditDB.activity_logs`) with BSON UTC timestamps, secret sanitization, indexed queries, and `$group` aggregations
- **Enterprise Reports (R1–R3)** backed by SQL Server views (`database/sql/04_views.sql`)

---

## 2. Technology Stack
- **Backend & OOP:** Python 3.14, Abstract Base Classes (`abc`), layered architecture, dataclasses, `contextlib`, `PBKDF2-HMAC-SHA256` password hashing.
- **Relational Database:** Microsoft SQL Server (`AgroMarketDB`), `pyodbc`, parameterized SQL (`?`), computed columns, CHECK/FK constraints, views, `DENSE_RANK()`, and `SERIALIZABLE` transactions.
- **NoSQL Audit Database:** MongoDB (`AgroMarketAuditDB`), `pymongo`, BSON UTC timestamps, indexes, and aggregation pipelines (`$group`, `$project`, `$sort`).
- **REST API & AI ML:** FastAPI, Uvicorn, Pydantic v2, scikit-learn `RandomForestRegressor`, pandas, numpy, joblib.
- **Testing:** `pytest` (existing Pydantic validation tests + new service, business rule, report, audit logging, and web API tests).

---

## 3. Folder Structure
```text
AgroMarket-Intelligence/
├── entity/                  # 11 pure OOP domain entities (zero SQL imports)
├── dao/
│   ├── interfaces/          # ABC DAO contracts
│   └── implementations/     # BaseSQLDAO + concrete SQL Server DAOs
├── service/
│   └── implementations/     # RBAC, transactions, AI freshness, pricing, reports
├── exception/               # AgroMarketPlatformError hierarchy
├── util/                    # config, constants, db_connection, mongo_connection, security, validators
├── logging_service/         # MongoDB ActivityLogger & ActivityLogService
├── reports/                 # ASCII table formatters for R1–R3 and audit logs
├── main/                    # Role-based interactive CLI portals (run.py)
├── web/                     # Local HTTP JSON server + HTML/CSS/JS dashboard (web_app.py)
├── app/                     # Existing FastAPI REST API & trained RandomForest ML model
├── database/sql/            # Idempotent numbered SQL Server scripts (01–08)
├── diagrams/                # Mermaid architecture, ER, and workflow diagrams
├── tests/                   # Existing Pydantic tests + capstone unit/API tests
├── run.py                   # CLI composition root
├── web_app.py               # Web dashboard entry point
├── .env.example             # Environment variable template
├── .gitignore               # Protects .env, venv/, __pycache__/
└── requirements.txt
```

---

## 4. Database Schema & SQL Scripts
Run in order in SSMS against SQL Server (`AMMA\SQLEXPRESS` / `AgroMarketDB`):
1. [`database/sql/01_create_database.sql`](database/sql/01_create_database.sql)
2. [`database/sql/02_create_tables.sql`](database/sql/02_create_tables.sql) *(10 core tables + `AppUser`)*
3. [`database/sql/03_constraints_and_indexes.sql`](database/sql/03_constraints_and_indexes.sql)
4. [`database/sql/04_views.sql`](database/sql/04_views.sql) *(R1–R3 reporting views)*
5. [`database/sql/05_report_queries.sql`](database/sql/05_report_queries.sql)
6. [`database/sql/06_transaction_examples.sql`](database/sql/06_transaction_examples.sql)
7. [`database/sql/07_joins_demonstration.sql`](database/sql/07_joins_demonstration.sql)

See Mermaid diagrams in:
- [`diagrams/architecture.md`](diagrams/architecture.md)
- [`diagrams/er_diagram.md`](diagrams/er_diagram.md)
- [`diagrams/workflow.md`](diagrams/workflow.md)

---

## 5. Setup & Running Locally
```powershell
# 1. Copy environment template and configure SQL Server + MongoDB settings
copy .env.example .env

# 2. Install dependencies (inside venv)
venv\Scripts\python.exe -m pip install -r requirements.txt

# 3. Run the interactive CLI portal
venv\Scripts\python.exe run.py

# 4. Run the Web Visualization Dashboard (http://127.0.0.1:8000)
venv\Scripts\python.exe web_app.py

# 5. Run the existing FastAPI REST API (Swagger at http://127.0.0.1:8000/docs)
venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

### Demo Portal Accounts (seeded in `dbo.AppUser`)
| Role | User Code | Email | Password |
|---|---|---|---|
| `MARKET_ADMIN` | `ADM-001` | `admin@agromarket.local` | `Admin@123` |
| `FARMER` *(linked to Ravi Kumar)* | `FRM-001` | `ravi.test@example.com` | `Farmer@123` |
| `BUYER` *(linked to Priya Sharma)* | `BUY-001` | `priya.test@example.com` | `Buyer@123` |

---

## 6. Enterprise Reports (R1–R3)
- **R1 – Farmer Revenue & Sales Performance** (`dbo.vw_FarmerSalesPerformance`): Total produce items, batches, non-cancelled units sold, and revenue per farmer.
- **R2 – Batch Inventory & Expiry Risk** (`dbo.vw_BatchInventoryStatus`): Available/reserved stock, utilization %, days until expiry, and `HIGH`/`MEDIUM`/`LOW` spoilage risk flag.
- **R3 – Top Produce Demand Ranking** (`dbo.vw_TopProduceDemand`): `DENSE_RANK()` of produce items by gross sales value, order lines, units ordered, and average price.

---

## 7. MongoDB Activity Audit Logging
- **Database / Collection:** `AgroMarketAuditDB.activity_logs`
- **Indexes:** `idx_record_id`, `idx_timestamp_desc`, `idx_operation_name`, `idx_performed_by`
- **Security:** Strips password/token/secret fields before writing BSON UTC documents.
- **Policy:** Logged *after* SQL transactions commit; failures raise explicit `AUDIT_LOG_ERROR` alerts rather than being silently ignored.

---

## 8. Enterprise Differentiators (v2.0)
- **Benchmarked Freshness ML (`v2.0.0`):** 1,200-row physics-grounded decay dataset comparing `RandomForestRegressor` vs. `GradientBoostingRegressor` (`R² = 0.9543`, `MAE = 1.12d`, `RMSE = 1.97d`, 5-fold CV RMSE `2.07d`), saved with [`freshness_model_card.json`](app/ai/models/freshness_model_card.json).
- **7-Day Demand Forecast & Dynamic Pricing ML (`v1.0.0`):** 720-row elasticity/seasonality dataset (`R² = 0.9483`, `MAE = 12.19 kg`), optimizing markdowns to maximize revenue while clearing expiring stock.
- **AI-FEFO Smart Allocation & Spoilage Alerts:** Automatically allocates buyer requests across non-expired batches ordered by shortest AI remaining shelf life, calculating projected waste prevented (kg & INR saved).
- **Tamper-Evident SHA-256 Audit Chain:** MongoDB `activity_logs` records are linked via `prev_hash` + `entry_hash` with one-click integrity verification (`/api/audit/verify`).
- **Public QR Traceability Passport:** Scannable SVG QR codes (`/trace/{batch_id}/qr`) linking to consumer-friendly farm-to-fork provenance pages (`/trace/{batch_id}`).
- **Production Readiness & CI/CD:** `/health/live`, `/health/ready`, RFC-7807 domain exception handlers, multi-threaded overselling proof test, `Dockerfile`, and `.github/workflows/ci.yml`.

---

## 9. Running Tests
```powershell
venv\Scripts\python.exe -m pytest -v
```
