# AgroMarket Intelligence v2.0 — Hexaware Viva & Live Demo Guide

Use this 1-page cheat sheet for your capstone evaluation, code review, or technical interview.

---

## 1. 60-Second Elevator Pitch
> "AgroMarket Intelligence is a fault-tolerant, AI-powered agricultural marketplace built with a strict layered architecture (`main/web/FastAPI` → `service` → `dao` → **SQL Server** + **MongoDB**).
> Beyond full CRUD and RBAC, I solved three real cold-chain business problems:
> 1. **Overselling under concurrency** — prevented via `SERIALIZABLE` transactions and `UPDLOCK, HOLDLOCK` row locks, proven with a 10-thread race-condition test.
> 2. **Post-harvest food spoilage** — addressed with benchmarked **GradientBoosting ML models** for Freshness (`R² = 0.9543`) and 7-Day Demand (`R² = 0.9483`), driving **AI-FEFO allocation**, **spoilage alerts**, and **dynamic markdown pricing**.
> 3. **Provenance & audit trust** — delivered via scannable **QR Traceability Passports** and **SHA-256 hash-chained MongoDB audit logs** that mathematically detect tampering."

---

## 2. 5-Minute Live Demo Script

1. **Show Readiness & Architecture (`1 min`)**
   - Open `http://127.0.0.1:8000/health/ready` (FastAPI) → show all 4 checks green (`sql_server`, `mongodb`, `freshness_model`, `demand_model`).
   - Show `/api/model/metrics` → show real `R²`, `MAE`, `RMSE`, and 5-fold CV benchmarks.
2. **Show Web Dashboard (`2 min`)**
   - Run `venv\Scripts\python.exe web_app.py` and log in as **Admin** (`ADM-001` / `Admin@123`).
   - Highlight the **Critical Spoilage Alert Banner** (Batch #1 expiring → ₹4,160 at risk).
   - Run the **AI-FEFO Smart Allocator** (`Tomato`, `15 kg`) → show waste prevented (₹600).
   - Show **Reports (R1–R3)** backed by live SQL Server views (`vw_FarmerSalesPerformance`, `vw_BatchInventoryStatus`, `vw_TopProduceDemand`).
3. **Show QR Traceability Passport (`1 min`)**
   - Go to **Produce & Inventory** → click **QR / View** on Batch #1 (`/trace/1`).
   - Show live telemetry, timeline, AI freshness grade, and scannable SVG QR code (`/trace/1/qr`).
4. **Show Tamper-Evident Audit Chain (`1 min`)**
   - Go to **MongoDB Audit Logs** → click **Verify SHA-256 Chain** → green **CHAIN INTACT**.
   - Run `venv\Scripts\python.exe -m pytest -v` → show **46 tests passing** including the **10-thread concurrency overselling proof** and **tamper-detection test**.

---

## 3. Tough Evaluator Q&A (Ready Answers)

- **Q: Are your ML datasets real-world?**
  *A:* They are physics-grounded synthetic datasets modeling monotonic shelf-life decay under temperature/humidity stress and price-elasticity demand curves. Because the preprocessing, training, benchmarking, and model-card pipeline is decoupled, real mandi or IoT sensor CSVs can drop straight in with zero code changes.

- **Q: Why both SQL Server and MongoDB?**
  *A:* Relational ACID transactions (`Orders`, `OrderItem`, `Inventory`) belong in **SQL Server** where foreign keys, CHECK constraints, and `SERIALIZABLE` locking guarantee consistency. High-volume append-only **audit logs** with flexible `details` payloads and `$group` aggregations fit **MongoDB** naturally.

- **Q: How do you guarantee SQL and MongoDB stay consistent?**
  *A:* Audit logging runs strictly *after* the SQL transaction commits. If MongoDB is unreachable, `ActivityLogger` never swallows the error — it raises an explicit `AUDIT_LOG_ERROR` so operators immediately detect audit interruption.

- **Q: Why `GradientBoostingRegressor` instead of `RandomForestRegressor`?**
  *A:* I benchmarked both using 5-fold cross-validation (`freshness_model.py`). `GradientBoostingRegressor` achieved lower RMSE and higher `R²` (`0.9543`) on test data, and the selection + metrics are persisted transparently in `freshness_model_card.json`.

- **Q: How do you prevent negative inventory when 10 buyers buy at the same time?**
  *A:* `OrderService.add_order_item()` opens a `SERIALIZABLE` SQL Server transaction with `WITH (UPDLOCK, HOLDLOCK)` and executes a conditional `UPDATE ... WHERE available_quantity >= ?`. `test_concurrency_inventory.py` proves 10 racing buyers yield exactly 1 success and 9 clean `InsufficientInventoryException` rejections.

- **Q: How does SHA-256 audit hash-chaining work?**
  *A:* Each log computes `SHA-256(prev_hash + op + record_id + actor + timestamp + canonical_details)`. Modifying, deleting, or reordering *any* historical document breaks the chain immediately when `/api/audit/verify` recomputes it.

---

## 4. Safe Commands to Push to GitHub (Activating CI)

`.gitignore` already protects `.env`, `venv/`, and `__pycache__/`:

```powershell
git init
git add .
git status   # Confirm .env and venv/ are NOT listed!
git commit -m "AgroMarket Intelligence v2.0 capstone platform"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo>.git
git push -u origin main
```

Once pushed, `.github/workflows/ci.yml` runs automatically on every push and PR.
