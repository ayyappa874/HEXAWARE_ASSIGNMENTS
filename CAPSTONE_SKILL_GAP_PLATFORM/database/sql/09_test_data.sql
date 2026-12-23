/* ============================================================================
   Script: 09_test_data.sql
   Purpose: Create the isolated SkillGapDB_Test database with identical schema,
            constraints, and views for automated pytest integration testing.
   Execution Order: 9 of 10
   Safety: Never run destructive tests against SkillGapDB (production/dev data).
   ============================================================================ */

IF DB_ID(N'SkillGapDB_Test') IS NULL
BEGIN
    CREATE DATABASE SkillGapDB_Test;
    PRINT 'Database SkillGapDB_Test created successfully.';
END
ELSE
BEGIN
    PRINT 'Database SkillGapDB_Test already exists.';
END
GO

USE SkillGapDB_Test;
GO

/* Drop in reverse dependency order if re-initializing test schema */
IF OBJECT_ID(N'dbo.vw_EmployeeTargetRoleSkillGap', N'V') IS NOT NULL DROP VIEW dbo.vw_EmployeeTargetRoleSkillGap;
IF OBJECT_ID(N'dbo.vw_CourseAvailability', N'V') IS NOT NULL DROP VIEW dbo.vw_CourseAvailability;
IF OBJECT_ID(N'dbo.PendingEmployee', N'U') IS NOT NULL DROP TABLE dbo.PendingEmployee;
IF OBJECT_ID(N'dbo.Enrolment', N'U') IS NOT NULL DROP TABLE dbo.Enrolment;
IF OBJECT_ID(N'dbo.CourseSkill', N'U') IS NOT NULL DROP TABLE dbo.CourseSkill;
IF OBJECT_ID(N'dbo.Course', N'U') IS NOT NULL DROP TABLE dbo.Course;
IF OBJECT_ID(N'dbo.EmployeeSkill', N'U') IS NOT NULL DROP TABLE dbo.EmployeeSkill;
IF OBJECT_ID(N'dbo.RoleSkillRequirement', N'U') IS NOT NULL DROP TABLE dbo.RoleSkillRequirement;
IF OBJECT_ID(N'dbo.Employee', N'U') IS NOT NULL DROP TABLE dbo.Employee;
IF OBJECT_ID(N'dbo.Skill', N'U') IS NOT NULL DROP TABLE dbo.Skill;
IF OBJECT_ID(N'dbo.Role', N'U') IS NOT NULL DROP TABLE dbo.Role;
GO

CREATE TABLE dbo.Role (
    RoleId      INT           IDENTITY(1,1) NOT NULL CONSTRAINT PK_Test_Role PRIMARY KEY,
    RoleName    NVARCHAR(100) NOT NULL CONSTRAINT UQ_Test_Role_RoleName UNIQUE,
    Description NVARCHAR(500) NULL,
    CreatedAt   DATETIME2     NOT NULL CONSTRAINT DF_Test_Role_CreatedAt DEFAULT SYSUTCDATETIME()
);

CREATE TABLE dbo.Skill (
    SkillId     INT           IDENTITY(1,1) NOT NULL CONSTRAINT PK_Test_Skill PRIMARY KEY,
    SkillName   NVARCHAR(100) NOT NULL CONSTRAINT UQ_Test_Skill_SkillName UNIQUE,
    Category    NVARCHAR(80)  NOT NULL,
    Description NVARCHAR(500) NULL,
    CreatedAt   DATETIME2     NOT NULL CONSTRAINT DF_Test_Skill_CreatedAt DEFAULT SYSUTCDATETIME()
);

CREATE TABLE dbo.Employee (
    EmployeeId   INT           IDENTITY(1,1) NOT NULL CONSTRAINT PK_Test_Employee PRIMARY KEY,
    EmployeeCode NVARCHAR(20)  NOT NULL CONSTRAINT UQ_Test_Employee_Code UNIQUE,
    FullName     NVARCHAR(120) NOT NULL,
    Email        NVARCHAR(150) NOT NULL CONSTRAINT UQ_Test_Employee_Email UNIQUE,
    PasswordHash NVARCHAR(256) NOT NULL,
    UserRole     NVARCHAR(20)  NOT NULL CONSTRAINT CK_Test_Employee_UserRole CHECK (UserRole IN ('EMPLOYEE', 'MANAGER', 'LD_ADMIN')),
    RoleId       INT           NOT NULL CONSTRAINT FK_Test_Employee_Role FOREIGN KEY REFERENCES dbo.Role(RoleId),
    ManagerId    INT           NULL     CONSTRAINT FK_Test_Employee_Manager FOREIGN KEY REFERENCES dbo.Employee(EmployeeId),
    IsActive     BIT           NOT NULL CONSTRAINT DF_Test_Employee_IsActive DEFAULT (1),
    CreatedAt    DATETIME2     NOT NULL CONSTRAINT DF_Test_Employee_CreatedAt DEFAULT SYSUTCDATETIME()
);

CREATE TABLE dbo.RoleSkillRequirement (
    RequirementId INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_Test_RSR PRIMARY KEY,
    RoleId        INT NOT NULL CONSTRAINT FK_Test_RSR_Role FOREIGN KEY REFERENCES dbo.Role(RoleId),
    SkillId       INT NOT NULL CONSTRAINT FK_Test_RSR_Skill FOREIGN KEY REFERENCES dbo.Skill(SkillId),
    RequiredLevel INT NOT NULL CONSTRAINT CK_Test_RSR_Level CHECK (RequiredLevel BETWEEN 1 AND 5),
    CONSTRAINT UQ_Test_RSR_Role_Skill UNIQUE (RoleId, SkillId)
);

CREATE TABLE dbo.EmployeeSkill (
    EmployeeSkillId INT       IDENTITY(1,1) NOT NULL CONSTRAINT PK_Test_ES PRIMARY KEY,
    EmployeeId      INT       NOT NULL CONSTRAINT FK_Test_ES_Emp FOREIGN KEY REFERENCES dbo.Employee(EmployeeId),
    SkillId         INT       NOT NULL CONSTRAINT FK_Test_ES_Skill FOREIGN KEY REFERENCES dbo.Skill(SkillId),
    CurrentLevel    INT       NOT NULL CONSTRAINT CK_Test_ES_Level CHECK (CurrentLevel BETWEEN 1 AND 5),
    LastUpdated     DATETIME2 NOT NULL CONSTRAINT DF_Test_ES_Updated DEFAULT SYSUTCDATETIME(),
    CONSTRAINT UQ_Test_ES_Emp_Skill UNIQUE (EmployeeId, SkillId)
);

CREATE TABLE dbo.Course (
    CourseId    INT           IDENTITY(1,1) NOT NULL CONSTRAINT PK_Test_Course PRIMARY KEY,
    CourseCode  NVARCHAR(30)  NOT NULL CONSTRAINT UQ_Test_Course_Code UNIQUE,
    Title       NVARCHAR(150) NOT NULL,
    Description NVARCHAR(500) NULL,
    Capacity    INT           NOT NULL CONSTRAINT CK_Test_Course_Capacity CHECK (Capacity > 0),
    IsActive    BIT           NOT NULL CONSTRAINT DF_Test_Course_Active DEFAULT (1),
    CreatedAt   DATETIME2     NOT NULL CONSTRAINT DF_Test_Course_CreatedAt DEFAULT SYSUTCDATETIME()
);

CREATE TABLE dbo.CourseSkill (
    CourseSkillId INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_Test_CS PRIMARY KEY,
    CourseId      INT NOT NULL CONSTRAINT FK_Test_CS_Course FOREIGN KEY REFERENCES dbo.Course(CourseId),
    SkillId       INT NOT NULL CONSTRAINT FK_Test_CS_Skill FOREIGN KEY REFERENCES dbo.Skill(SkillId),
    CONSTRAINT UQ_Test_CS_Course_Skill UNIQUE (CourseId, SkillId)
);

CREATE TABLE dbo.Enrolment (
    EnrolmentId INT          IDENTITY(1,1) NOT NULL CONSTRAINT PK_Test_Enrolment PRIMARY KEY,
    EmployeeId  INT          NOT NULL CONSTRAINT FK_Test_Enr_Emp FOREIGN KEY REFERENCES dbo.Employee(EmployeeId),
    CourseId    INT          NOT NULL CONSTRAINT FK_Test_Enr_Course FOREIGN KEY REFERENCES dbo.Course(CourseId),
    Status      NVARCHAR(20) NOT NULL CONSTRAINT CK_Test_Enr_Status CHECK (Status IN ('WAITLISTED', 'ENROLLED', 'COMPLETED', 'DROPPED')),
    EnrolledAt  DATETIME2    NOT NULL CONSTRAINT DF_Test_Enr_EnrolledAt DEFAULT SYSUTCDATETIME(),
    CompletedAt DATETIME2    NULL,
    UpdatedAt   DATETIME2    NOT NULL CONSTRAINT DF_Test_Enr_UpdatedAt DEFAULT SYSUTCDATETIME(),
    CONSTRAINT UQ_Test_Enr_Emp_Course UNIQUE (EmployeeId, CourseId),
    CONSTRAINT CK_Test_Enr_CompletedAt CHECK ((Status = 'COMPLETED' AND CompletedAt IS NOT NULL) OR (Status <> 'COMPLETED'))
);

CREATE TABLE dbo.PendingEmployee (
    RequestId    INT           IDENTITY(1,1) NOT NULL CONSTRAINT PK_Test_PendingEmployee PRIMARY KEY,
    EmployeeCode NVARCHAR(20)  NOT NULL,
    FullName     NVARCHAR(120) NOT NULL,
    Email        NVARCHAR(150) NOT NULL,
    PasswordHash NVARCHAR(256) NOT NULL,
    UserRole     NVARCHAR(20)  NOT NULL CONSTRAINT CK_Test_Pending_UserRole CHECK (UserRole IN ('EMPLOYEE', 'MANAGER', 'LD_ADMIN')),
    RoleId       INT           NOT NULL CONSTRAINT FK_Test_Pending_Role FOREIGN KEY REFERENCES dbo.Role(RoleId),
    ManagerId    INT           NULL     CONSTRAINT FK_Test_Pending_Manager FOREIGN KEY REFERENCES dbo.Employee(EmployeeId),
    Status       NVARCHAR(20)  NOT NULL CONSTRAINT CK_Test_Pending_Status CHECK (Status IN ('PENDING', 'APPROVED', 'REJECTED')) DEFAULT (N'PENDING'),
    RequestedBy  NVARCHAR(80)  NOT NULL,
    ReviewedBy   INT           NULL     CONSTRAINT FK_Test_Pending_Reviewer FOREIGN KEY REFERENCES dbo.Employee(EmployeeId),
    RequestedAt  DATETIME2     NOT NULL CONSTRAINT DF_Test_Pending_RequestedAt DEFAULT SYSUTCDATETIME(),
    ReviewedAt   DATETIME2     NULL
);

CREATE UNIQUE NONCLUSTERED INDEX UQ_Test_Pending_ActiveCode
    ON dbo.PendingEmployee (EmployeeCode) WHERE Status = N'PENDING';
CREATE UNIQUE NONCLUSTERED INDEX UQ_Test_Pending_ActiveEmail
    ON dbo.PendingEmployee (Email) WHERE Status = N'PENDING';
GO

CREATE VIEW dbo.vw_CourseAvailability
AS
SELECT
    c.CourseId,
    c.CourseCode,
    c.Title,
    c.Capacity,
    c.IsActive,
    COUNT(e.EnrolmentId) AS TotalEnrolments,
    SUM(CASE WHEN e.Status = N'ENROLLED'   THEN 1 ELSE 0 END) AS ActiveEnrolments,
    SUM(CASE WHEN e.Status = N'WAITLISTED' THEN 1 ELSE 0 END) AS WaitlistedEnrolments,
    SUM(CASE WHEN e.Status = N'COMPLETED'  THEN 1 ELSE 0 END) AS CompletedEnrolments,
    SUM(CASE WHEN e.Status = N'DROPPED'    THEN 1 ELSE 0 END) AS DroppedEnrolments,
    c.Capacity - SUM(CASE WHEN e.Status = N'ENROLLED' THEN 1 ELSE 0 END) AS AvailableSeats
FROM dbo.Course AS c
LEFT JOIN dbo.Enrolment AS e
    ON c.CourseId = e.CourseId
GROUP BY c.CourseId, c.CourseCode, c.Title, c.Capacity, c.IsActive;
GO

CREATE VIEW dbo.vw_EmployeeTargetRoleSkillGap
AS
SELECT
    emp.EmployeeId,
    emp.EmployeeCode,
    emp.FullName AS EmployeeName,
    currRole.RoleId AS CurrentRoleId,
    currRole.RoleName AS CurrentRoleName,
    targetRole.RoleId AS TargetRoleId,
    targetRole.RoleName AS TargetRoleName,
    s.SkillId,
    s.SkillName,
    ISNULL(es.CurrentLevel, 0) AS CurrentLevel,
    rsr.RequiredLevel,
    CASE
        WHEN rsr.RequiredLevel - ISNULL(es.CurrentLevel, 0) > 0
            THEN rsr.RequiredLevel - ISNULL(es.CurrentLevel, 0)
        ELSE 0
    END AS SkillGap,
    CASE WHEN es.EmployeeSkillId IS NULL THEN 1 ELSE 0 END AS IsMissingSkill
FROM dbo.Employee AS emp
INNER JOIN dbo.Role AS currRole ON emp.RoleId = currRole.RoleId
CROSS JOIN dbo.Role AS targetRole
INNER JOIN dbo.RoleSkillRequirement AS rsr ON targetRole.RoleId = rsr.RoleId
INNER JOIN dbo.Skill AS s ON rsr.SkillId = s.SkillId
LEFT JOIN dbo.EmployeeSkill AS es ON emp.EmployeeId = es.EmployeeId AND rsr.SkillId = es.SkillId;
GO
