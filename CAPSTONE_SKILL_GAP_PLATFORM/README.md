# Skill-Gap and Upskilling Learning Platform

**Hexaware Capstone Project | Python 3 + Microsoft SQL Server + MongoDB**

---

## 1. Project Title
**Skill-Gap and Upskilling Learning Platform**

---

## 2. Problem Statement
Organizations frequently struggle to identify precise technical gaps between an employee's current competencies and target job-role requirements, recommend relevant training, prevent course overbooking under concurrent enrolments, manage fair waitlists, and maintain an auditable history of skill progression after training completion.

---

## 3. Objectives
- Maintain normalized employee, organizational role, skill, and training course records in **Microsoft SQL Server (3NF)**.
- Calculate employee-to-target-role skill gaps accurately and recommend courses mapped to missing or weak skills.
- Enforce course capacity limits, duplicate-enrolment prevention, FIFO waitlist promotion, and atomic course-completion skill progression via SQL transactions.
- Deliver analytical reports (**R1–R3**) through SQL views/queries and Python console formatters.
- Record an auditable history of successful business operations in **MongoDB (`SkillGapAuditDB.activity_logs`)**.
- Enforce **role-based access control (RBAC)** across **Employee**, **Manager**, and **L&D Admin** portals.

---

## 4. Features
- **FR1:** Role & skill catalog CRUD, multi-skill role mappings, proficiency validation (`1–5`).
- **FR2:** Employee registration, role assignment, skill profile management, and RBAC-scoped views.
- **FR3:** Skill-gap calculation (`max(0, RequiredLevel - CurrentLevel)`), missing skill detection, and course recommendations.
- **FR4:** Course creation/updates, course-skill mapping, capacity enforcement, waitlisting, drops, and FIFO waitlist promotion.
- **FR5:** Atomic course completion updating enrolment status (`COMPLETED`) and increasing mapped employee skills (capped at `5`) while logging previous and updated levels.
- **Reports R1–R3:** Skill Gap per Employee, Course Completion Rate, and Most Required Skills Across Roles.
- **MongoDB Audit Logs:** BSON UTC timestamp logging, search by `record_id`, UTC date-range queries, operation/performer filtering, and MongoDB aggregation counts.

---

## 5. Technology Stack
- **Backend:** Python 3 (`3.14`), OOP, Abstract Base Classes (`abc`), layered architecture, type hints, standard library `hashlib` (`PBKDF2-HMAC-SHA256`), `dataclasses`, `contextlib`.
- **Relational Database:** Microsoft SQL Server, SSMS, `pyodbc`, parameterized SQL (`?`), SQL joins, views, constraints, and `SERIALIZABLE` transactions.
- **NoSQL Database:** MongoDB, `pymongo`, BSON UTC datetimes, indexes, filtering, and aggregation pipelines (`$group`, `$project`, `$sort`).
- **Testing:** `pytest` (36 in-memory unit tests + 3 live SQL Server/MongoDB integration tests against isolated test databases).
- **Tooling:** VS Code / Antigravity, Git, GitHub, Python virtual environment (`.venv`), Mermaid + draw.io.

---

## 6. Architecture
The project follows a strict downward-dependency layered architecture (`main` $\rightarrow$ `service` $\rightarrow$ `dao` $\rightarrow$ SQL Server, and `service` $\rightarrow$ `logging_service` $\rightarrow$ MongoDB):

- See [diagrams/architecture.md](diagrams/architecture.md) and [diagrams/workflow.md](diagrams/workflow.md).
- **Structural notes (improvements preserving the prescribed layout):**
  - Added [dao/implementations/base_dao.py](dao/implementations/base_dao.py) (`BaseSQLDAO`) to centralize parameterized query execution, transaction cursor handling, and `pyodbc.Error` translation without duplicating boilerplate across the 5 DAOs.
  - Added [diagrams/er_diagram.drawio](diagrams/er_diagram.drawio) alongside [diagrams/er_diagram.md](diagrams/er_diagram.md) for direct opening in draw.io.
  - Added [tests/test_integration_db.py](tests/test_integration_db.py) for end-to-end transaction/rollback/audit verification against `SkillGapDB_Test` and `SkillGapAuditDB_Test`.

---

## 7. Project Folder Structure
```text
skill platform/
├── entity/
│   ├── __init__.py
│   ├── employee.py
│   ├── role.py
│   ├── skill.py
│   ├── role_skill_requirement.py
│   ├── employee_skill.py
│   ├── course.py
│   ├── course_skill.py
│   └── enrolment.py
├── dao/
│   ├── __init__.py
│   ├── interfaces/
│   │   ├── __init__.py
│   │   ├── employee_dao_interface.py
│   │   ├── role_dao_interface.py
│   │   ├── skill_dao_interface.py
│   │   ├── course_dao_interface.py
│   │   └── enrolment_dao_interface.py
│   └── implementations/
│       ├── __init__.py
│       ├── base_dao.py
│       ├── employee_dao.py
│       ├── role_dao.py
│       ├── skill_dao.py
│       ├── course_dao.py
│       └── enrolment_dao.py
├── service/
│   ├── __init__.py
│   ├── interfaces/
│   │   ├── __init__.py
│   │   └── service_interfaces.py
│   └── implementations/
│       ├── __init__.py
│       ├── employee_service.py
│       ├── role_service.py
│       ├── skill_service.py
│       ├── skill_gap_service.py
│       ├── course_service.py
│       ├── enrolment_service.py
│       └── report_service.py
├── exception/
│   ├── __init__.py
│   ├── base_exception.py
│   ├── validation_exception.py
│   ├── not_found_exception.py
│   ├── duplicate_enrolment_exception.py
│   ├── course_full_exception.py
│   ├── invalid_skill_level_exception.py
│   └── business_rule_exception.py
├── util/
│   ├── __init__.py
│   ├── config.py
│   ├── constants.py
│   ├── db_connection.py
│   ├── mongo_connection.py
│   ├── security.py
│   └── validators.py
├── logging_service/
│   ├── __init__.py
│   ├── activity_logger.py
│   └── activity_log_service.py
├── reports/
│   ├── __init__.py
│   └── report_formatter.py
├── main/
│   ├── __init__.py
│   ├── main.py
│   ├── menu.py
│   ├── employee_menu.py
│   ├── manager_menu.py
│   └── admin_menu.py
├── diagrams/
│   ├── er_diagram.md
│   ├── er_diagram.drawio
│   ├── architecture.md
│   └── workflow.md
├── database/
│   └── sql/
│       ├── 01_create_database.sql
│       ├── 02_create_tables.sql
│       ├── 03_constraints_and_indexes.sql
│       ├── 04_insert_master_data.sql
│       ├── 05_insert_transaction_data.sql
│       ├── 06_views.sql
│       ├── 07_report_queries.sql
│       ├── 08_transaction_examples.sql
│       ├── 09_test_data.sql
│       └── 10_joins_demonstration.sql
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_employee.py
│   ├── test_role.py
│   ├── test_skill_gap.py
│   ├── test_course.py
│   ├── test_enrolment.py
│   ├── test_business_rules.py
│   ├── test_reports.py
│   ├── test_activity_logging.py
│   ├── test_integration_db.py
│   └── test_web_api.py
├── web/
│   ├── __init__.py
│   ├── server.py
│   └── static/
│       ├── index.html
│       ├── styles.css
│       └── app.js
├── .env.example
├── .gitignore
├── requirements.txt
├── README.md
├── run.py
└── web_app.py
```

---

## 8. ER Diagram
The full Mermaid ER diagram and 3NF normalization summary are located in [diagrams/er_diagram.md](diagrams/er_diagram.md), with a directly openable draw.io diagram in [diagrams/er_diagram.drawio](diagrams/er_diagram.drawio).

---

## 9. Database Design
`SkillGapDB` is normalized to **Third Normal Form (3NF)** across eight tables:
1. `Role` (`RoleId` PK, `RoleName` UQ)
2. `Skill` (`SkillId` PK, `SkillName` UQ, `Category`)
3. `Employee` (`EmployeeId` PK, `EmployeeCode` UQ, `Email` UQ, `PasswordHash`, `UserRole` CK, `RoleId` FK, `ManagerId` self-FK)
4. `RoleSkillRequirement` (`RequirementId` PK, `RoleId` FK, `SkillId` FK, `RequiredLevel` CK `1..5`, `UQ(RoleId, SkillId)`)
5. `EmployeeSkill` (`EmployeeSkillId` PK, `EmployeeId` FK, `SkillId` FK, `CurrentLevel` CK `1..5`, `UQ(EmployeeId, SkillId)`)
6. `Course` (`CourseId` PK, `CourseCode` UQ, `Title`, `Capacity` CK `> 0`)
7. `CourseSkill` (`CourseSkillId` PK, `CourseId` FK, `SkillId` FK, `UQ(CourseId, SkillId)`)
8. `Enrolment` (`EnrolmentId` PK, `EmployeeId` FK, `CourseId` FK, `Status` CK, `EnrolledAt`, `CompletedAt`, `UQ(EmployeeId, CourseId)`)
9. `PendingEmployee` (`RequestId` PK, `RoleId` FK, `ManagerId` FK, `ReviewedBy` FK, `Status` CK `PENDING/APPROVED/REJECTED`, filtered unique indexes on active `EmployeeCode` and `Email`) — stages new employee requests until L&D Admin approval.

Reporting views in `06_views.sql`:
- `dbo.vw_CourseAvailability` — dynamically computes active seats, waitlisted counts, completed counts, and `AvailableSeats`.
- `dbo.vw_EmployeeTargetRoleSkillGap` — compares every employee's current levels against target role requirements.

---

## 10. SQL Server Setup
1. Install **Microsoft SQL Server** (e.g., SQL Server Express), **SSMS**, and **ODBC Driver 17 (or 18) for SQL Server**.
2. Ensure **SQL Server** and **SQL Server Browser** services are running (`services.msc`).
3. Open SSMS and connect using Windows Authentication (or SQL Authentication).

---

## 11. MongoDB Setup
1. Install **MongoDB Community Server** (running as a Windows service on `mongodb://localhost:27017`) and optionally **MongoDB Compass**.
2. The database `SkillGapAuditDB` and collection `activity_logs` are created automatically by the application on startup/first insert, along with indexes on `record_id`, `timestamp`, `operation_name`, and `performed_by`.

---

## 12. Python Environment Setup
```powershell
cd "C:\Users\ASUS\OneDrive\Desktop\skill platform"
python -m venv .venv
.venv\Scripts\Activate.ps1
```

---

## 13. Dependency Installation
```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
```
Dependencies: `pyodbc>=5.1.0`, `pymongo>=4.6.0`, `pytest>=8.0.0`.

---

## 14. Configuration
Copy `.env.example` to `.env` and fill in your local connection values (`.env` is excluded by `.gitignore`):
```env
SQL_SERVER=YOUR_SERVER\SQLEXPRESS
SQL_DATABASE=SkillGapDB
SQL_TEST_DATABASE=SkillGapDB_Test
SQL_DRIVER=ODBC Driver 17 for SQL Server
SQL_TRUSTED_CONNECTION=yes
SQL_USERNAME=
SQL_PASSWORD=

MONGO_URI=mongodb://localhost:27017
MONGO_DATABASE=SkillGapAuditDB
MONGO_TEST_DATABASE=SkillGapAuditDB_Test
```

---

## 15. Database Script Execution Order
Run the scripts in `database/sql/` sequentially inside SSMS:
1. `01_create_database.sql`
2. `02_create_tables.sql`
3. `03_constraints_and_indexes.sql`
4. `04_insert_master_data.sql` (6 Roles, 9 Skills, 7 Employees, 6 Courses)
5. `05_insert_transaction_data.sql` (18 RoleSkillRequirements, 19 EmployeeSkills, 11 CourseSkills, 22 Enrolments)
6. `06_views.sql`
7. `07_report_queries.sql`
8. `08_transaction_examples.sql`
9. `09_test_data.sql` (creates `SkillGapDB_Test`)
10. `10_joins_demonstration.sql`

---

## 16. How to Run the Application

### Option A: Mandatory Console Application (`run.py`)
```powershell
.venv\Scripts\python.exe run.py
```

### Option B: Interactive Web Visualization Dashboard (`web_app.py`)
Built using Python's built-in `http.server` (zero extra dependencies) wired directly to the same `service/` layer:
```powershell
.venv\Scripts\python.exe web_app.py
```
Then open **`http://127.0.0.1:8000`** in your browser.
Sample demo login accounts (password: `Learn@123`, stored as salted PBKDF2-SHA256 hashes):
- **L&D Admin:** `EMP-101` (`ayyappa874@gmail.com`)
- **Manager:** `EMP-102` (`vikram.nair@skillgap.local`), `EMP-103` (`priya.kulkarni@skillgap.local`) (demo password: `Learn@123`)
- **Employee:** `EMP-104`..`EMP-107`

---

## 17. Functional Requirement & Business Rule Traceability Matrix

| Requirement / Rule / Test | Description | Primary Implementation Files |
|---|---|---|
| **FR1** | Skills, roles, and required proficiency (`1–5`) | `service/implementations/role_service.py`, `skill_service.py`, `dao/implementations/role_dao.py`, `skill_dao.py` |
| **FR2** | Employee registration, role assignment, skill profiles | `service/implementations/employee_service.py`, `dao/implementations/employee_dao.py` |
| **FR3** | Skill-gap calculation (`max(0, Required - Current)`) & course recommendations | `service/implementations/skill_gap_service.py`, `06_views.sql` |
| **FR4** | Course management, skill mapping, capacity, waitlists, FIFO promotion | `service/implementations/course_service.py`, `enrolment_service.py` |
| **FR5** | Course completion & skill increase (capped at 5) + audit history | `service/implementations/enrolment_service.py`, `logging_service/activity_logger.py` |
| **BR1** | Full course assigns `WAITLISTED` status | `enrolment_service.py` (`enrol_employee`) |
| **BR2** | Prevent duplicate employee-course enrolments | `enrolment_service.py` + `UQ_Enrolment_Employee_Course` (`03_constraints_and_indexes.sql`) |
| **BR3** | Skill levels increase only after mapped course completion | `employee_service.py` (`update_employee_skill`), `enrolment_service.py` (`complete_course`) |
| **BR4** | Proficiency levels validated strictly between `1` and `5` | `util/validators.py`, `entity/employee_skill.py`, `role_skill_requirement.py`, `CK_*` SQL constraints |
| **R1** | Skill Gap per Employee | `service/implementations/report_service.py`, `07_report_queries.sql`, `reports/report_formatter.py` |
| **R2** | Course Completion Rate | `report_service.py`, `course_dao.py`, `06_views.sql`, `07_report_queries.sql` |
| **R3** | Most Required Skills Across Roles | `report_service.py`, `role_dao.py`, `07_report_queries.sql` |
| **TC01–TC02, TC16–TC17** | Employee creation, validation, `NotFoundException` | `tests/test_employee.py`, `tests/test_course.py` |
| **TC03–TC04** | Valid/invalid skill levels (`1–5`) | `tests/test_role.py` |
| **TC05–TC06, TC08–TC09** | Enrolment, waitlisting, completion, skill boost & cap at `5` | `tests/test_enrolment.py` |
| **TC07, TC10, TC11** | Duplicate rejection, BR3 block, lifecycle & FIFO promotion | `tests/test_business_rules.py` |
| **TC12** | Skill-gap calculation & course recommendations | `tests/test_skill_gap.py` |
| **TC13–TC15** | Reports R1, R2, and R3 | `tests/test_reports.py` |
| **TC18–TC20** | MongoDB activity logging, record/date search, aggregation counts | `tests/test_activity_logging.py` |
| **SQL/Mongo Integration** | Live `SkillGapDB_Test` constraints, commit/rollback, `SkillGapAuditDB_Test` | `tests/test_integration_db.py` |

---

## 18. Reports
- **R1 – Skill Gap per Employee:** Displays employee code/name, target role, skill, current level, required level, individual gap, and total gap score.
- **R2 – Course Completion Rate:** Displays total, completed, active, and waitlisted enrolments per course. **Formula:**
  $$\text{CompletionPercentage} = \frac{\text{CompletedEnrolments}}{\text{TotalEnrolments}} \times 100.0$$
  where `TotalEnrolments` counts all enrolment rows for the course (`ENROLLED + WAITLISTED + COMPLETED + DROPPED`), guarded against zero with `NULLIF(..., 0)` so courses with zero enrolments report `0.00%`.
- **R3 – Most Required Skills Across Roles:** Ranks skills by number of requiring roles and average required proficiency using `DENSE_RANK()`.

---

## 19. MongoDB Activity Logging
- **Database / Collection:** `SkillGapAuditDB.activity_logs`
- **Document Structure:** `operation_name`, `record_id`, `performed_by`, `timestamp` (BSON UTC `datetime`), `details` (sanitized to strip password/secret keys).
- **Indexes:** `idx_record_id`, `idx_timestamp_desc`, `idx_operation_name`, `idx_performed_by`.
- **Unavailable MongoDB Policy:** Logging runs only *after* SQL transactions commit. Errors are **never silently swallowed**: if MongoDB fails or is unreachable, `ActivityLogger` raises `SkillGapPlatformError(error_code="AUDIT_LOG_ERROR")` so the caller sees an explicit `[Platform Error]` alert and operators know audit capture was interrupted.

---

## 20. Unit & Integration Testing
Run the full `pytest` suite (36 unit tests + 3 live integration tests against `SkillGapDB_Test` and `SkillGapAuditDB_Test`):
```powershell
.venv\Scripts\python.exe -m pytest -v
```
All **42 tests** pass (`42 passed`).

---

## 21. Sample Execution
```text
==============================================
 SKILL-GAP AND UPSKILLING LEARNING PLATFORM
==============================================
Employee Code or Email: ayyappa874@gmail.com
Password:
Welcome, Ayyappa [EMP-101 | Role: LD_ADMIN]!

Select an option (1-6 or S): 4
--- REPORTS ---
Select an option (1-4): 2

R2 - Course Completion Rate:
+---------+-------------------------------------+-------+-----------+--------+------------+--------------+
| Code    | Course Name                         | Total | Completed | Active | Waitlisted | Completion % |
+---------+-------------------------------------+-------+-----------+--------+------------+--------------+
| CRS-103 | MongoDB Aggregation & Indexing      | 3     | 1         | 2      | 0          | 33.33%       |
...
```

---

## 22. Known Limitations
1. **Educational Authentication:** Uses salted `PBKDF2-HMAC-SHA256` local password verification in the CLI without session tokens, MFA, password-reset emails, or enterprise SSO/IAM.
2. **Local Interfaces:** Includes a console CLI (`run.py`) and a local standard-library web dashboard (`web_app.py` with in-memory session tokens); production deployments should add HTTPS, rate limiting, and hardened WSGI/ASGI serving.
3. **Cross-Database Two-Phase Commit:** SQL Server and MongoDB do not share a distributed XA transaction; SQL Server commits first and MongoDB logs immediately after (raising an explicit `AUDIT_LOG_ERROR` if MongoDB fails).
4. **Strict BR2 Unique Constraint:** Because `UQ_Enrolment_Employee_Course` enforces one row per `(EmployeeId, CourseId)`, a `DROPPED` learner cannot create a second enrolment row for the same course.

---

## 23. Future Enhancements
- Production REST API deployment (FastAPI/React) with HTTPS and enterprise SSO/OAuth2.
- Support for re-enrolment workflows (e.g., archived/historical enrolment attempts).
- Automated email/Slack notifications when a waitlisted learner is promoted to `ENROLLED`.
- Manager skill-endorsement workflows and competency expiry reminders.

---

## 24. Repository & AI-Assisted Development Notice
- **GitHub Repository:** [https://github.com/ayyappa874/HEXAWARE_ASSIGNMENTS](https://github.com/ayyappa874/HEXAWARE_ASSIGNMENTS) (directory: `CAPSTONE_SKILL_GAP_PLATFORM/`). `.gitignore` protects `.env`, `.venv/`, and `__pycache__/`.
- **AI-Assisted Development Acknowledgment:** This capstone implementation was developed interactively using Antigravity as an AI mentoring and engineering partner, with all database schemas, business rules, SQL scripts, and automated tests verified directly against local SQL Server and MongoDB instances.
