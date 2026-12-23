/* ============================================================================
   Script: 03_constraints_and_indexes.sql
   Purpose: Add Foreign Keys, UNIQUE constraints, CHECK constraints (BR2, BR4),
            and performance indexes on frequently queried columns.
   Execution Order: 3 of 10
   ============================================================================ */

USE SkillGapDB;
GO

/* --------------------------------------------------------------------------
   1. UNIQUE CONSTRAINTS (Natural Keys & Duplicate-Mapping Prevention)
   -------------------------------------------------------------------------- */
ALTER TABLE dbo.Role
    ADD CONSTRAINT UQ_Role_RoleName UNIQUE (RoleName);

ALTER TABLE dbo.Skill
    ADD CONSTRAINT UQ_Skill_SkillName UNIQUE (SkillName);

ALTER TABLE dbo.Employee
    ADD CONSTRAINT UQ_Employee_EmployeeCode UNIQUE (EmployeeCode),
        CONSTRAINT UQ_Employee_Email UNIQUE (Email);

ALTER TABLE dbo.RoleSkillRequirement
    ADD CONSTRAINT UQ_RoleSkillRequirement_Role_Skill UNIQUE (RoleId, SkillId);

ALTER TABLE dbo.EmployeeSkill
    ADD CONSTRAINT UQ_EmployeeSkill_Employee_Skill UNIQUE (EmployeeId, SkillId);

ALTER TABLE dbo.Course
    ADD CONSTRAINT UQ_Course_CourseCode UNIQUE (CourseCode);

ALTER TABLE dbo.CourseSkill
    ADD CONSTRAINT UQ_CourseSkill_Course_Skill UNIQUE (CourseId, SkillId);

-- BR2: Enforce at database level that an employee cannot enrol in the same course twice
ALTER TABLE dbo.Enrolment
    ADD CONSTRAINT UQ_Enrolment_Employee_Course UNIQUE (EmployeeId, CourseId);
GO

/* --------------------------------------------------------------------------
   2. FOREIGN KEY CONSTRAINTS (Referential Integrity)
   -------------------------------------------------------------------------- */
ALTER TABLE dbo.Employee
    ADD CONSTRAINT FK_Employee_Role FOREIGN KEY (RoleId)
            REFERENCES dbo.Role (RoleId),
        CONSTRAINT FK_Employee_Manager FOREIGN KEY (ManagerId)
            REFERENCES dbo.Employee (EmployeeId);

ALTER TABLE dbo.RoleSkillRequirement
    ADD CONSTRAINT FK_RoleSkillRequirement_Role FOREIGN KEY (RoleId)
            REFERENCES dbo.Role (RoleId),
        CONSTRAINT FK_RoleSkillRequirement_Skill FOREIGN KEY (SkillId)
            REFERENCES dbo.Skill (SkillId);

ALTER TABLE dbo.EmployeeSkill
    ADD CONSTRAINT FK_EmployeeSkill_Employee FOREIGN KEY (EmployeeId)
            REFERENCES dbo.Employee (EmployeeId),
        CONSTRAINT FK_EmployeeSkill_Skill FOREIGN KEY (SkillId)
            REFERENCES dbo.Skill (SkillId);

ALTER TABLE dbo.CourseSkill
    ADD CONSTRAINT FK_CourseSkill_Course FOREIGN KEY (CourseId)
            REFERENCES dbo.Course (CourseId),
        CONSTRAINT FK_CourseSkill_Skill FOREIGN KEY (SkillId)
            REFERENCES dbo.Skill (SkillId);

ALTER TABLE dbo.Enrolment
    ADD CONSTRAINT FK_Enrolment_Employee FOREIGN KEY (EmployeeId)
            REFERENCES dbo.Employee (EmployeeId),
        CONSTRAINT FK_Enrolment_Course FOREIGN KEY (CourseId)
            REFERENCES dbo.Course (CourseId);
GO

/* --------------------------------------------------------------------------
   3. CHECK CONSTRAINTS (BR4 Proficiency 1-5, Capacity > 0, Valid Statuses)
   -------------------------------------------------------------------------- */
ALTER TABLE dbo.Employee
    ADD CONSTRAINT CK_Employee_UserRole
        CHECK (UserRole IN ('EMPLOYEE', 'MANAGER', 'LD_ADMIN'));

ALTER TABLE dbo.RoleSkillRequirement
    ADD CONSTRAINT CK_RoleSkillRequirement_RequiredLevel
        CHECK (RequiredLevel BETWEEN 1 AND 5);

ALTER TABLE dbo.EmployeeSkill
    ADD CONSTRAINT CK_EmployeeSkill_CurrentLevel
        CHECK (CurrentLevel BETWEEN 1 AND 5);

ALTER TABLE dbo.Course
    ADD CONSTRAINT CK_Course_Capacity
        CHECK (Capacity > 0);

ALTER TABLE dbo.Enrolment
    ADD CONSTRAINT CK_Enrolment_Status
        CHECK (Status IN ('WAITLISTED', 'ENROLLED', 'COMPLETED', 'DROPPED')),
        CONSTRAINT CK_Enrolment_CompletedAt
        CHECK ((Status = 'COMPLETED' AND CompletedAt IS NOT NULL) OR (Status <> 'COMPLETED'));
GO

/* --------------------------------------------------------------------------
   4. NON-CLUSTERED INDEXES FOR SEARCH & REPORTING WORKLOADS
   -------------------------------------------------------------------------- */
CREATE NONCLUSTERED INDEX IX_Employee_RoleId
    ON dbo.Employee (RoleId);

CREATE NONCLUSTERED INDEX IX_Employee_ManagerId
    ON dbo.Employee (ManagerId)
    WHERE ManagerId IS NOT NULL;

CREATE NONCLUSTERED INDEX IX_RoleSkillRequirement_SkillId
    ON dbo.RoleSkillRequirement (SkillId);

CREATE NONCLUSTERED INDEX IX_EmployeeSkill_SkillId
    ON dbo.EmployeeSkill (SkillId);

CREATE NONCLUSTERED INDEX IX_CourseSkill_SkillId
    ON dbo.CourseSkill (SkillId);

-- Supports seat-availability counts and FIFO waitlist ordering
CREATE NONCLUSTERED INDEX IX_Enrolment_Course_Status_EnrolledAt
    ON dbo.Enrolment (CourseId, Status, EnrolledAt, EnrolmentId);

CREATE NONCLUSTERED INDEX IX_Enrolment_Employee_Status
    ON dbo.Enrolment (EmployeeId, Status);

/* PendingEmployee Constraints & Filtered Indexes */
ALTER TABLE dbo.PendingEmployee
    ADD CONSTRAINT FK_PendingEmployee_Role FOREIGN KEY (RoleId)
            REFERENCES dbo.Role (RoleId),
        CONSTRAINT FK_PendingEmployee_Manager FOREIGN KEY (ManagerId)
            REFERENCES dbo.Employee (EmployeeId),
        CONSTRAINT FK_PendingEmployee_Reviewer FOREIGN KEY (ReviewedBy)
            REFERENCES dbo.Employee (EmployeeId),
        CONSTRAINT CK_PendingEmployee_UserRole
            CHECK (UserRole IN ('EMPLOYEE', 'MANAGER', 'LD_ADMIN')),
        CONSTRAINT CK_PendingEmployee_Status
            CHECK (Status IN ('PENDING', 'APPROVED', 'REJECTED'));

CREATE UNIQUE NONCLUSTERED INDEX UQ_PendingEmployee_ActiveCode
    ON dbo.PendingEmployee (EmployeeCode)
    WHERE Status = N'PENDING';

CREATE UNIQUE NONCLUSTERED INDEX UQ_PendingEmployee_ActiveEmail
    ON dbo.PendingEmployee (Email)
    WHERE Status = N'PENDING';

CREATE NONCLUSTERED INDEX IX_PendingEmployee_Status
    ON dbo.PendingEmployee (Status, RequestedAt);
GO
