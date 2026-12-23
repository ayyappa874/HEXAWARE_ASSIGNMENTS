# Hexaware Training Portfolio & Capstone Projects

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![SQL Server](https://img.shields.io/badge/SQL_Server-2025-CC2927?logo=microsoftsqlserver&logoColor=white)
![MongoDB](https://img.shields.io/badge/MongoDB-8.0-47A248?logo=mongodb&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-v2.0-009688?logo=fastapi&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-ML-F7931E?logo=scikitlearn&logoColor=white)
![Tests](https://img.shields.io/badge/pytest-88_passing-0A9EDC?logo=pytest&logoColor=white)

A structured portfolio of **16 daily engineering labs** and **2 full-stack capstone platforms** completed by **Samberapu Ayyappa** as part of the **Hexaware Training Program**, spanning Problem Solving, Agile/Scrum, Microsoft SQL Server, MongoDB, Python OOP, FastAPI, Machine Learning, and Production Engineering.

---

## Flagship Capstone Projects

| Project | Highlights | Stack | Verification |
| :--- | :--- | :--- | :--- |
| [**AgroMarket Intelligence v2.0**](INCREMENTAL_CAPSTONE_AGROMARKET/)<br>`INCREMENTAL_CAPSTONE_AGROMARKET/` | AI-powered agricultural marketplace with **GradientBoosting Freshness (`R² = 0.9543`)** & **7-Day Demand (`R² = 0.9483`)** models, **AI-FEFO** smart batch allocation, spoilage alerts, dynamic pricing, scannable **QR Traceability Passports**, and **SHA-256 hash-chained** MongoDB audit logs. Includes CLI portals, Web Dashboard, FastAPI (`v2.0`, RFC-7807 errors, `/health/ready`), `Dockerfile`, and GitHub Actions CI. | Python 3, SQL Server, MongoDB, FastAPI, scikit-learn, `segno`, `pytest` | **46 passed** (incl. 10-thread concurrency proof, live SQL rollback, tamper detection) |
| [**Skill-Gap & Upskilling Platform**](CAPSTONE_SKILL_GAP_PLATFORM/)<br>`CAPSTONE_SKILL_GAP_PLATFORM/` | Layered enterprise learning platform with 3NF schema, employee-to-role skill-gap calculation, capacity & **FIFO waitlist promotion** via `SERIALIZABLE` transactions, atomic course completion skill upgrades, RBAC (**Employee / Manager / L&D Admin**), R1–R3 reports, CLI & local web dashboard. | Python 3, SQL Server, MongoDB, `pyodbc`, `pymongo`, `pytest` | **42 passed** (unit + live SQL/Mongo integration tests) |

---

## Training Curriculum & Daily Assignments (Day 1 – Day 16)

### Track 1: Problem Solving, Data Structures & Agile / Scrum

| Day | Folder | Topics & Deliverables |
| :---: | :--- | :--- |
| 01 | [`DAY1_ASSIGNMENT/`](DAY1_ASSIGNMENT/) | Retail Order Desk — pseudocode, dry runs, CSV order analysis & practical record |
| 02 | [`DAY2_ASSIGNMENT/`](DAY2_ASSIGNMENT/) | E-Commerce Catalogue & Traffic Analysis — Problem Solving & Data Structures II (Python stdlib) |
| 03 | [`DAY3_ASSIGNMENT/`](DAY3_ASSIGNMENT/) | Agile & Scrum Foundations — Online Grocery Delivery backlog, INVEST user stories, DoR/DoD & sprint planning |
| 04 | [`DAY4_ASSIGNMENT/`](DAY4_ASSIGNMENT/) | Doing Scrum (Sprint Simulation) — Digital Wallet mid-sprint change, burndown charts, impediments & retrospective |

### Track 2: Relational & NoSQL Databases (SQL Server & MongoDB)

| Day | Folder | Topics & Deliverables |
| :---: | :--- | :--- |
| 05 | [`DAY5_ASSIGNMENT/`](DAY5_ASSIGNMENT/) | Retail Inventory & Product Reviews — SQL schema/constraints, seed data, MongoDB validators & CRUD |
| 06 | [`DAY6_ASSIGNMENT/`](DAY6_ASSIGNMENT/) | Retail Sales Reporting — SQL Server & MongoDB analytics with execution evidence |
| 07 | [`DAY7_ASSIGNMENT/`](DAY7_ASSIGNMENT/) | Logistics Shipment Analysis — advanced SQL Server reports & MongoDB aggregation scripts |
| 08 | [`DAY8_ASSIGNMENT/`](DAY8_ASSIGNMENT/) | Database Assignment Sets 1 & 2 (documentation & practical records) |
| 09 | [`DAY9_ASSIGNMENT/`](DAY9_ASSIGNMENT/) | SQL Server & MongoDB Workflows — insurance premium processing, retail fulfilment & status aggregations |
| 10 | [`DAY_10_ASSIGNMENT/`](DAY_10_ASSIGNMENT/) | Retail Price Change Audit — SQL triggers, test evidence & MongoDB Change Streams (`watch_changes.js`) |

### Track 3: Core & Advanced Python Engineering

| Day | Folder | Topics & Deliverables |
| :---: | :--- | :--- |
| 11 | [`DAY_11_ASSIGNMENT/`](DAY_11_ASSIGNMENT/) | Python Fundamentals — interpreter/memory model, `match/case`, control flow, type hints & boundary tests |
| 12 | [`DAY_12_ASSIGNMENT/`](DAY_12_ASSIGNMENT/) | OOP & Inheritance — Insurance Policy Hierarchy, collections & reporting |
| 13 | [`DAY_13_ASSIGNMENT/`](DAY_13_ASSIGNMENT/) | Modern Python — dunder methods, hashing, string APIs, dataclasses, typing, `Protocol` & benchmarking |
| 14 | [`DAY_14_ASSIGNMENT/`](DAY_14_ASSIGNMENT/) | Data Structures & State — Course Waitlist implementation (Python stdlib) |
| 15 | [`DAY_15_ASSIGNMENT/`](DAY_15_ASSIGNMENT/) | Dates & Time Zones — Invoice Due-Date & Time-Zone Calculator |
| 16 | [`DAY_16_ASSIGNMENT/`](DAY_16_ASSIGNMENT/) | Data Engineering & Logging — payment-file ingestion, server-log analytics & sales SQL reconciliation |

---

## Repository Structure

```text
HEXAWARE_ASSIGNMENTS/
├── INCREMENTAL_CAPSTONE_AGROMARKET/      # Flagship Capstone: AgroMarket Intelligence v2.0
├── CAPSTONE_SKILL_GAP_PLATFORM/          # Capstone: Skill-Gap & Upskilling Learning Platform
├── DAY1_ASSIGNMENT/ ... DAY4_ASSIGNMENT/ # Track 1: Problem Solving, DS & Agile/Scrum
├── DAY5_ASSIGNMENT/ ... DAY_10_ASSIGNMENT/ # Track 2: SQL Server & MongoDB
├── DAY_11_ASSIGNMENT/ ... DAY_16_ASSIGNMENT/ # Track 3: Core & Advanced Python
└── README.md                             # Portfolio overview & navigation
```

---

## Core Tech Stack

- **Languages:** Python 3.11+, T-SQL (Microsoft SQL Server), JavaScript (MongoDB shell & Web UI), HTML/CSS
- **Databases:** Microsoft SQL Server (`pyodbc`, 3NF, Views, Triggers, `SERIALIZABLE` Transactions), MongoDB (`pymongo`, Validators, Change Streams, Aggregation Pipelines, Hash-Chained Audit Logs)
- **APIs & AI/ML:** FastAPI, Uvicorn, Pydantic v2, scikit-learn (`GradientBoostingRegressor`, `RandomForestRegressor`), pandas, numpy, joblib, `segno` (QR SVG)
- **Quality & DevOps:** `pytest`, multi-threaded concurrency tests, Docker, GitHub Actions CI, Mermaid diagrams

---

## Quick Start (Capstones)

Each capstone is self-contained with its own `README.md`, `.env.example`, and `requirements.txt`:

```powershell
# Run AgroMarket Intelligence v2.0
cd INCREMENTAL_CAPSTONE_AGROMARKET
copy .env.example .env
pip install -r requirements.txt
pytest -v
python web_app.py        # Web Dashboard: http://127.0.0.1:8000
# or: uvicorn app.main:app --reload  # FastAPI + /docs + /health/ready
```

```powershell
# Run Skill-Gap & Upskilling Platform
cd CAPSTONE_SKILL_GAP_PLATFORM
copy .env.example .env
pip install -r requirements.txt
pytest -v
python run.py            # CLI Portal
```

---

## Author

**Samberapu Ayyappa**  
GitHub: [@ayyappa874](https://github.com/ayyappa874) · Repository: [HEXAWARE_ASSIGNMENTS](https://github.com/ayyappa874/HEXAWARE_ASSIGNMENTS)

*All assignments and capstone projects are organized for clarity, reproducibility, and security (secrets excluded via `.gitignore` and `.env.example` templates).*
