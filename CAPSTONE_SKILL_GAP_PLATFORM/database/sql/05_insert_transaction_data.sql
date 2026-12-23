/* ============================================================================
   Script: 05_insert_transaction_data.sql
   Purpose: Populate RoleSkillRequirement, EmployeeSkill, CourseSkill, and
            Enrolment (>= 15 enrolment transactions across all lifecycle states).
   Execution Order: 5 of 10
   ============================================================================ */

USE SkillGapDB;
GO

/* Lookup helper CTE/variables via natural keys for deterministic inserts */
DECLARE @R_Junior  INT = (SELECT RoleId FROM dbo.Role WHERE RoleName = N'Junior Python Developer');
DECLARE @R_Backend INT = (SELECT RoleId FROM dbo.Role WHERE RoleName = N'Backend Python Engineer');
DECLARE @R_Data    INT = (SELECT RoleId FROM dbo.Role WHERE RoleName = N'Data Engineer');
DECLARE @R_Cloud   INT = (SELECT RoleId FROM dbo.Role WHERE RoleName = N'Cloud & DevOps Engineer');
DECLARE @R_Manager INT = (SELECT RoleId FROM dbo.Role WHERE RoleName = N'Engineering Manager');

DECLARE @S_Python  INT = (SELECT SkillId FROM dbo.Skill WHERE SkillName = N'Python Programming');
DECLARE @S_SQL     INT = (SELECT SkillId FROM dbo.Skill WHERE SkillName = N'SQL Server & T-SQL');
DECLARE @S_Mongo   INT = (SELECT SkillId FROM dbo.Skill WHERE SkillName = N'MongoDB & NoSQL');
DECLARE @S_REST    INT = (SELECT SkillId FROM dbo.Skill WHERE SkillName = N'REST API Design');
DECLARE @S_Pytest  INT = (SELECT SkillId FROM dbo.Skill WHERE SkillName = N'Unit Testing with pytest');
DECLARE @S_Model   INT = (SELECT SkillId FROM dbo.Skill WHERE SkillName = N'Data Modeling & Normalization');
DECLARE @S_Git     INT = (SELECT SkillId FROM dbo.Skill WHERE SkillName = N'Git & CI/CD');
DECLARE @S_Cloud   INT = (SELECT SkillId FROM dbo.Skill WHERE SkillName = N'Cloud Architecture Basics');

/* --------------------------------------------------------------------------
   1. RoleSkillRequirement (18 mappings)
   -------------------------------------------------------------------------- */
INSERT INTO dbo.RoleSkillRequirement (RoleId, SkillId, RequiredLevel)
VALUES
    (@R_Junior,  @S_Python, 3),
    (@R_Junior,  @S_SQL,    2),
    (@R_Junior,  @S_Pytest, 2),
    (@R_Junior,  @S_Git,    2),

    (@R_Backend, @S_Python, 4),
    (@R_Backend, @S_SQL,    4),
    (@R_Backend, @S_Mongo,  3),
    (@R_Backend, @S_REST,   4),
    (@R_Backend, @S_Pytest, 4),

    (@R_Data,    @S_Python, 3),
    (@R_Data,    @S_SQL,    5),
    (@R_Data,    @S_Mongo,  4),
    (@R_Data,    @S_Model,  4),

    (@R_Cloud,   @S_Python, 3),
    (@R_Cloud,   @S_Git,    4),
    (@R_Cloud,   @S_Cloud,  4),

    (@R_Manager, @S_Python, 3),
    (@R_Manager, @S_Model,  3);

/* --------------------------------------------------------------------------
   2. EmployeeSkill (19 records leaving realistic gaps & missing skills)
   -------------------------------------------------------------------------- */
DECLARE @E102 INT = (SELECT EmployeeId FROM dbo.Employee WHERE EmployeeCode = N'EMP-102');
DECLARE @E103 INT = (SELECT EmployeeId FROM dbo.Employee WHERE EmployeeCode = N'EMP-103');
DECLARE @E104 INT = (SELECT EmployeeId FROM dbo.Employee WHERE EmployeeCode = N'EMP-104');
DECLARE @E105 INT = (SELECT EmployeeId FROM dbo.Employee WHERE EmployeeCode = N'EMP-105');
DECLARE @E106 INT = (SELECT EmployeeId FROM dbo.Employee WHERE EmployeeCode = N'EMP-106');
DECLARE @E107 INT = (SELECT EmployeeId FROM dbo.Employee WHERE EmployeeCode = N'EMP-107');

INSERT INTO dbo.EmployeeSkill (EmployeeId, SkillId, CurrentLevel, LastUpdated)
VALUES
    -- EMP-102 (Vikram - Manager)
    (@E102, @S_Python, 4, '2026-10-01T10:00:00'),
    (@E102, @S_SQL,    4, '2026-10-01T10:00:00'),
    (@E102, @S_Model,  3, '2026-10-01T10:00:00'),
    (@E102, @S_REST,   4, '2026-10-15T12:00:00'),

    -- EMP-103 (Priya - Manager)
    (@E103, @S_Python, 3, '2026-10-05T09:00:00'),
    (@E103, @S_Cloud,  4, '2026-10-20T11:30:00'),
    (@E103, @S_Git,    4, '2026-10-20T11:30:00'),

    -- EMP-104 (Rohan - Junior Python Dev targeting Backend Python Engineer)
    (@E104, @S_Python, 3, '2026-10-18T14:00:00'),
    (@E104, @S_SQL,    2, '2026-10-18T14:00:00'),
    (@E104, @S_Mongo,  2, '2026-10-22T16:00:00'),
    (@E104, @S_Git,    2, '2026-10-18T14:00:00'),
    -- Intentionally missing REST API Design & Unit Testing with pytest for Backend gap demo

    -- EMP-105 (Meera - Backend Python Engineer)
    (@E105, @S_Python, 4, '2026-10-10T09:00:00'),
    (@E105, @S_SQL,    3, '2026-10-25T15:00:00'),
    (@E105, @S_REST,   3, '2026-10-10T09:00:00'),
    (@E105, @S_Pytest, 2, '2026-10-10T09:00:00'),

    -- EMP-106 (Arjun - Data Engineer)
    (@E106, @S_Python, 3, '2026-10-12T11:00:00'),
    (@E106, @S_SQL,    3, '2026-10-12T11:00:00'),
    (@E106, @S_Pytest, 3, '2026-10-28T17:00:00'),
    -- Intentionally missing MongoDB & Data Modeling

    -- EMP-107 (Sneha - Cloud & DevOps Engineer, newly onboarded with 1 skill)
    (@E107, @S_Python, 2, '2026-11-01T09:30:00');

/* --------------------------------------------------------------------------
   3. CourseSkill (11 mappings)
   -------------------------------------------------------------------------- */
DECLARE @C101 INT = (SELECT CourseId FROM dbo.Course WHERE CourseCode = N'CRS-101');
DECLARE @C102 INT = (SELECT CourseId FROM dbo.Course WHERE CourseCode = N'CRS-102');
DECLARE @C103 INT = (SELECT CourseId FROM dbo.Course WHERE CourseCode = N'CRS-103');
DECLARE @C104 INT = (SELECT CourseId FROM dbo.Course WHERE CourseCode = N'CRS-104');
DECLARE @C105 INT = (SELECT CourseId FROM dbo.Course WHERE CourseCode = N'CRS-105');
DECLARE @C106 INT = (SELECT CourseId FROM dbo.Course WHERE CourseCode = N'CRS-106');

INSERT INTO dbo.CourseSkill (CourseId, SkillId)
VALUES
    (@C101, @S_Python),
    (@C101, @S_Pytest),
    (@C102, @S_SQL),
    (@C102, @S_Model),
    (@C103, @S_Mongo),
    (@C103, @S_Model),
    (@C104, @S_Pytest),
    (@C104, @S_Python),
    (@C105, @S_REST),
    (@C106, @S_Cloud),
    (@C106, @S_Git);

/* --------------------------------------------------------------------------
   4. Enrolment (22 transaction records across all statuses & waitlists)
   -------------------------------------------------------------------------- */
INSERT INTO dbo.Enrolment (EmployeeId, CourseId, Status, EnrolledAt, CompletedAt, UpdatedAt)
VALUES
    -- CRS-101 (Capacity 3: 2 ENROLLED, 1 COMPLETED, 1 DROPPED)
    (@E104, @C101, N'COMPLETED',  '2026-10-01T09:00:00', '2026-10-18T14:00:00', '2026-10-18T14:00:00'),
    (@E105, @C101, N'ENROLLED',   '2026-11-02T10:00:00', NULL,                  '2026-11-02T10:00:00'),
    (@E106, @C101, N'ENROLLED',   '2026-11-03T11:00:00', NULL,                  '2026-11-03T11:00:00'),
    (@E107, @C101, N'DROPPED',    '2026-11-04T09:30:00', NULL,                  '2026-11-06T16:00:00'),

    -- CRS-102 (Capacity 2: FULL with 2 ENROLLED + 2 WAITLISTED FIFO + 1 COMPLETED)
    (@E105, @C102, N'COMPLETED',  '2026-10-05T09:00:00', '2026-10-25T15:00:00', '2026-10-25T15:00:00'),
    (@E104, @C102, N'ENROLLED',   '2026-11-05T08:30:00', NULL,                  '2026-11-05T08:30:00'),
    (@E106, @C102, N'ENROLLED',   '2026-11-06T09:15:00', NULL,                  '2026-11-06T09:15:00'),
    (@E107, @C102, N'WAITLISTED', '2026-11-10T09:00:00', NULL,                  '2026-11-10T09:00:00'),
    (@E102, @C102, N'WAITLISTED', '2026-11-12T14:30:00', NULL,                  '2026-11-12T14:30:00'),

    -- CRS-103 (Capacity 3: 2 ENROLLED, 1 COMPLETED)
    (@E104, @C103, N'COMPLETED',  '2026-10-08T10:00:00', '2026-10-22T16:00:00', '2026-10-22T16:00:00'),
    (@E105, @C103, N'ENROLLED',   '2026-11-08T10:30:00', NULL,                  '2026-11-08T10:30:00'),
    (@E107, @C103, N'ENROLLED',   '2026-11-09T11:00:00', NULL,                  '2026-11-09T11:00:00'),

    -- CRS-104 (Capacity 3: 2 ENROLLED, 1 COMPLETED)
    (@E106, @C104, N'COMPLETED',  '2026-10-10T09:00:00', '2026-10-28T17:00:00', '2026-10-28T17:00:00'),
    (@E104, @C104, N'ENROLLED',   '2026-11-10T12:00:00', NULL,                  '2026-11-10T12:00:00'),
    (@E107, @C104, N'ENROLLED',   '2026-11-11T13:00:00', NULL,                  '2026-11-11T13:00:00'),

    -- CRS-105 (Capacity 4: 1 ENROLLED, 1 COMPLETED, 1 DROPPED)
    (@E102, @C105, N'COMPLETED',  '2026-10-01T10:00:00', '2026-10-15T12:00:00', '2026-10-15T12:00:00'),
    (@E104, @C105, N'ENROLLED',   '2026-11-12T09:00:00', NULL,                  '2026-11-12T09:00:00'),
    (@E105, @C105, N'DROPPED',    '2026-11-12T09:30:00', NULL,                  '2026-11-14T10:00:00'),

    -- CRS-106 (Capacity 2: FULL with 2 ENROLLED + 1 WAITLISTED + 1 COMPLETED)
    (@E103, @C106, N'COMPLETED',  '2026-10-03T09:00:00', '2026-10-20T11:30:00', '2026-10-20T11:30:00'),
    (@E102, @C106, N'ENROLLED',   '2026-11-13T10:00:00', NULL,                  '2026-11-13T10:00:00'),
    (@E105, @C106, N'ENROLLED',   '2026-11-14T11:00:00', NULL,                  '2026-11-14T11:00:00'),
    (@E104, @C106, N'WAITLISTED', '2026-11-15T10:15:00', NULL,                  '2026-11-15T10:15:00');
GO
