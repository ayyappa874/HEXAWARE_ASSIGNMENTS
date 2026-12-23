# Application, Enrolment Lifecycle & Transaction Workflows

## 1. Application Workflow

```mermaid
flowchart TD
    Start(["Start: python run.py"]) --> Login["Authenticate Employee Code / Email + Password"]
    Login -->|Invalid| LoginFail["Display AuthorizationException; retry or exit"]
    LoginFail --> Login
    Login -->|Valid| MainMenu["Main Menu: Portals / Reports / Activity Logs / Exit"]

    MainMenu -->|"1. Employee Portal"| EmpPortal["Profile, Skills, Skill Gap, Recommended Courses, Enrol, My Enrolments"]
    MainMenu -->|"2. Manager Portal"| MgrPortal["Team Employees, Team Skill Profiles, Gap Analysis, Team Progress"]
    MainMenu -->|"3. L&D Admin Portal"| AdminPortal["Manage Employees, Roles, Skills, Courses, Enrolments, Completion, Waitlists"]
    MainMenu -->|"4. Reports"| ReportsMenu["R1 Skill Gap, R2 Completion Rate, R3 Most Required Skills"]
    MainMenu -->|"5. MongoDB Activity Logs"| AuditMenu["Recent Logs, Search by ID/Date, Filter, Count Aggregation"]
    MainMenu -->|"6. Exit"| Stop(["Exit Cleanly"])

    EmpPortal --> MainMenu
    MgrPortal --> MainMenu
    AdminPortal --> MainMenu
    ReportsMenu --> MainMenu
    AuditMenu --> MainMenu
```

---

## 2. Course Enrolment Lifecycle (BR1, BR2, FIFO Waitlist)

```mermaid
stateDiagram-v2
    [*] --> ENROLLED : Enrol when AvailableSeats > 0
    [*] --> WAITLISTED : Enrol when AvailableSeats == 0 (BR1)
    WAITLISTED --> ENROLLED : Seat opens + FIFO Promotion (Earliest EnrolledAt)
    WAITLISTED --> DROPPED : Learner or Admin drops waitlist entry
    ENROLLED --> COMPLETED : L&D Admin records completion + Skills upgraded (BR3)
    ENROLLED --> DROPPED : Learner or Admin drops (triggers FIFO promotion)
    COMPLETED --> [*]
    DROPPED --> [*]
```

---

## 3. Database Transaction & MongoDB Audit Workflows

### A. Course Enrolment (`SERIALIZABLE` Transaction)

```mermaid
sequenceDiagram
    actor User
    participant ES as EnrolmentService
    participant DB as SQLServerConnectionManager
    participant SQL as SQL Server (SkillGapDB)
    participant Mongo as MongoDB (SkillGapAuditDB)

    User->>ES: enrol_employee(actor, employee_id, course_id)
    ES->>DB: BEGIN SERIALIZABLE TRANSACTION
    DB->>SQL: SELECT Course WITH (UPDLOCK, HOLDLOCK)
    DB->>SQL: Check existing Enrolment (BR2)
    alt Duplicate exists
        SQL-->>DB: Existing row found
        DB->>SQL: ROLLBACK TRANSACTION
        ES-->>User: Raise DuplicateEnrolmentException
    else No duplicate
        DB->>SQL: COUNT Active ENROLLED WITH (UPDLOCK, HOLDLOCK)
        alt ActiveCount < Capacity
            DB->>SQL: INSERT Enrolment (Status = ENROLLED)
        else Course Full (BR1)
            DB->>SQL: INSERT Enrolment (Status = WAITLISTED)
        end
        DB->>SQL: COMMIT TRANSACTION
        ES->>Mongo: insert_one(COURSE_ENROLLED or COURSE_WAITLISTED)
        ES-->>User: Return Enrolment
    end
```

### B. Course Completion & Atomic Skill Upgrade

```mermaid
sequenceDiagram
    actor Admin as L&D Admin
    participant ES as EnrolmentService
    participant DB as SQLServerConnectionManager
    participant SQL as SQL Server (SkillGapDB)
    participant Mongo as MongoDB (SkillGapAuditDB)

    Admin->>ES: complete_course(admin, enrolment_id)
    ES->>DB: BEGIN TRANSACTION
    DB->>SQL: Verify Enrolment.Status == ENROLLED
    DB->>SQL: UPDATE Enrolment SET Status = COMPLETED, CompletedAt = UTC
    DB->>SQL: SELECT CourseSkill mapped skills
    loop Each Mapped Skill
        DB->>SQL: UPSERT EmployeeSkill (min(5, CurrentLevel + 1))
    end
    alt Any SQL or constraint step fails
        DB->>SQL: ROLLBACK TRANSACTION (both tables reverted)
        ES-->>Admin: Raise Error
    else All steps succeed
        DB->>SQL: COMMIT TRANSACTION
        ES->>Mongo: insert_one(COURSE_COMPLETED)
        ES->>Mongo: insert_one(SKILL_LEVEL_INCREASED with previous & updated level)
        ES-->>Admin: Return Completion Summary
    end
```
