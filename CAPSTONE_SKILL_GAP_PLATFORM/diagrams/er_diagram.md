# Entity-Relationship Diagram – SkillGapDB (3NF)

This document defines the normalized Third Normal Form (3NF) relational schema for **SkillGapDB** across all eight mandatory entities.

## Mermaid ER Diagram

```mermaid
erDiagram
    Role ||--o{ Employee : "assigned to"
    Employee ||--o{ Employee : "manages (ManagerId)"
    Role ||--o{ RoleSkillRequirement : "requires"
    Skill ||--o{ RoleSkillRequirement : "required by"
    Employee ||--o{ EmployeeSkill : "possesses"
    Skill ||--o{ EmployeeSkill : "belongs to"
    Course ||--o{ CourseSkill : "teaches"
    Skill ||--o{ CourseSkill : "taught by"
    Employee ||--o{ Enrolment : "enrols in"
    Course ||--o{ Enrolment : "receives"
    Role ||--o{ PendingEmployee : "requested for"
    Employee ||--o{ PendingEmployee : "reviews (ReviewedBy)"

    Role {
        int RoleId PK
        nvarchar RoleName UK
        nvarchar Description
        datetime2 CreatedAt
    }

    Skill {
        int SkillId PK
        nvarchar SkillName UK
        nvarchar Category
        nvarchar Description
        datetime2 CreatedAt
    }

    Employee {
        int EmployeeId PK
        nvarchar EmployeeCode UK
        nvarchar FullName
        nvarchar Email UK
        nvarchar PasswordHash
        nvarchar UserRole
        int RoleId FK
        int ManagerId FK
        bit IsActive
        datetime2 CreatedAt
    }

    RoleSkillRequirement {
        int RequirementId PK
        int RoleId FK
        int SkillId FK
        int RequiredLevel
    }

    EmployeeSkill {
        int EmployeeSkillId PK
        int EmployeeId FK
        int SkillId FK
        int CurrentLevel
        datetime2 LastUpdated
    }

    Course {
        int CourseId PK
        nvarchar CourseCode UK
        nvarchar Title
        nvarchar Description
        int Capacity
        bit IsActive
        datetime2 CreatedAt
    }

    CourseSkill {
        int CourseSkillId PK
        int CourseId FK
        int SkillId FK
    }

    Enrolment {
        int EnrolmentId PK
        int EmployeeId FK
        int CourseId FK
        nvarchar Status
        datetime2 EnrolledAt
        datetime2 CompletedAt
        datetime2 UpdatedAt
    }

    PendingEmployee {
        int RequestId PK
        nvarchar EmployeeCode
        nvarchar FullName
        nvarchar Email
        nvarchar UserRole
        int RoleId FK
        int ManagerId FK
        nvarchar Status
        nvarchar RequestedBy
        int ReviewedBy FK
        datetime2 RequestedAt
        datetime2 ReviewedAt
    }
```

---

## Relationship & Normalization Summary (3NF)

1. **1:N Relationships**
   - `Role (1) -> Employee (N)`: Each employee holds one primary organizational role (`RoleId`).
   - `Employee (1) -> Employee (N)`: Self-referencing `ManagerId` models reporting lines for Manager team scope and SQL `SELF JOIN` queries.

2. **M:N Relationships Resolved via Junction Tables**
   - `Role <-> Skill` resolved via **`RoleSkillRequirement`** with `UNIQUE (RoleId, SkillId)` and `CHECK (RequiredLevel BETWEEN 1 AND 5)`.
   - `Employee <-> Skill` resolved via **`EmployeeSkill`** with `UNIQUE (EmployeeId, SkillId)` and `CHECK (CurrentLevel BETWEEN 1 AND 5)`.
   - `Course <-> Skill` resolved via **`CourseSkill`** with `UNIQUE (CourseId, SkillId)`.
   - `Employee <-> Course` resolved via **`Enrolment`** with `UNIQUE (EmployeeId, CourseId)` (BR2), `Status IN ('WAITLISTED', 'ENROLLED', 'COMPLETED', 'DROPPED')`, and `EnrolledAt` for FIFO waitlist ordering.

3. **3NF Compliance & Approval Staging**
   - All attributes depend only on their entity's primary key (`*Id`).
   - Derived values such as `AvailableSeats` (`Course.Capacity - COUNT(ENROLLED)`) are computed dynamically via SQL views/queries rather than stored redundantly.
   - `PendingEmployee` stages new employee registration requests (`PENDING` / `APPROVED` / `REJECTED`) with filtered unique indexes (`UQ_PendingEmployee_ActiveCode`, `UQ_PendingEmployee_ActiveEmail`) so unapproved accounts never enter `Employee`.

---

## Opening or Recreating in draw.io

- **Direct File Open:** Open [er_diagram.drawio](er_diagram.drawio) directly in [app.diagrams.net](https://app.diagrams.net/) or the Draw.io VS Code extension.
- **Mermaid Import:** In draw.io, select **Arrange -> Insert -> Advanced -> Mermaid...** and paste the Mermaid block above to regenerate an editable diagram at any time.
