/* ============================================================================
   Script: 02_create_tables.sql
   Purpose: Create the 8 normalized (3NF) tables in SkillGapDB.
   Execution Order: 2 of 10
   Notes: Primary keys and NOT NULL/DEFAULT definitions are declared here.
          Foreign keys, UNIQUE constraints, CHECK constraints, and indexes are
          applied in 03_constraints_and_indexes.sql.
   ============================================================================ */

USE SkillGapDB;
GO

-- 1. Role (Master Table)
IF OBJECT_ID(N'dbo.Role', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.Role (
        RoleId      INT            IDENTITY(1,1) NOT NULL,
        RoleName    NVARCHAR(100)  NOT NULL,
        Description NVARCHAR(500)  NULL,
        CreatedAt   DATETIME2      NOT NULL CONSTRAINT DF_Role_CreatedAt DEFAULT SYSUTCDATETIME(),
        CONSTRAINT PK_Role PRIMARY KEY CLUSTERED (RoleId)
    );
END
GO

-- 2. Skill (Master Table)
IF OBJECT_ID(N'dbo.Skill', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.Skill (
        SkillId     INT            IDENTITY(1,1) NOT NULL,
        SkillName   NVARCHAR(100)  NOT NULL,
        Category    NVARCHAR(80)   NOT NULL,
        Description NVARCHAR(500)  NULL,
        CreatedAt   DATETIME2      NOT NULL CONSTRAINT DF_Skill_CreatedAt DEFAULT SYSUTCDATETIME(),
        CONSTRAINT PK_Skill PRIMARY KEY CLUSTERED (SkillId)
    );
END
GO

-- 3. Employee (Master Table)
IF OBJECT_ID(N'dbo.Employee', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.Employee (
        EmployeeId   INT            IDENTITY(1,1) NOT NULL,
        EmployeeCode NVARCHAR(20)   NOT NULL,
        FullName     NVARCHAR(120)  NOT NULL,
        Email        NVARCHAR(150)  NOT NULL,
        PasswordHash NVARCHAR(256)  NOT NULL,
        UserRole     NVARCHAR(20)   NOT NULL,
        RoleId       INT            NOT NULL,
        ManagerId    INT            NULL,
        IsActive     BIT            NOT NULL CONSTRAINT DF_Employee_IsActive DEFAULT (1),
        CreatedAt    DATETIME2      NOT NULL CONSTRAINT DF_Employee_CreatedAt DEFAULT SYSUTCDATETIME(),
        CONSTRAINT PK_Employee PRIMARY KEY CLUSTERED (EmployeeId)
    );
END
GO

-- 4. RoleSkillRequirement (Junction: Role M:N Skill)
IF OBJECT_ID(N'dbo.RoleSkillRequirement', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.RoleSkillRequirement (
        RequirementId INT IDENTITY(1,1) NOT NULL,
        RoleId        INT NOT NULL,
        SkillId       INT NOT NULL,
        RequiredLevel INT NOT NULL,
        CONSTRAINT PK_RoleSkillRequirement PRIMARY KEY CLUSTERED (RequirementId)
    );
END
GO

-- 5. EmployeeSkill (Junction: Employee M:N Skill)
IF OBJECT_ID(N'dbo.EmployeeSkill', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.EmployeeSkill (
        EmployeeSkillId INT       IDENTITY(1,1) NOT NULL,
        EmployeeId      INT       NOT NULL,
        SkillId         INT       NOT NULL,
        CurrentLevel    INT       NOT NULL,
        LastUpdated     DATETIME2 NOT NULL CONSTRAINT DF_EmployeeSkill_LastUpdated DEFAULT SYSUTCDATETIME(),
        CONSTRAINT PK_EmployeeSkill PRIMARY KEY CLUSTERED (EmployeeSkillId)
    );
END
GO

-- 6. Course (Master Table)
IF OBJECT_ID(N'dbo.Course', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.Course (
        CourseId    INT            IDENTITY(1,1) NOT NULL,
        CourseCode  NVARCHAR(30)   NOT NULL,
        Title       NVARCHAR(150)  NOT NULL,
        Description NVARCHAR(500)  NULL,
        Capacity    INT            NOT NULL,
        IsActive    BIT            NOT NULL CONSTRAINT DF_Course_IsActive DEFAULT (1),
        CreatedAt   DATETIME2      NOT NULL CONSTRAINT DF_Course_CreatedAt DEFAULT SYSUTCDATETIME(),
        CONSTRAINT PK_Course PRIMARY KEY CLUSTERED (CourseId)
    );
END
GO

-- 7. CourseSkill (Junction: Course M:N Skill)
IF OBJECT_ID(N'dbo.CourseSkill', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.CourseSkill (
        CourseSkillId INT IDENTITY(1,1) NOT NULL,
        CourseId      INT NOT NULL,
        SkillId       INT NOT NULL,
        CONSTRAINT PK_CourseSkill PRIMARY KEY CLUSTERED (CourseSkillId)
    );
END
GO

-- 8. Enrolment (Transaction / Junction: Employee M:N Course)
IF OBJECT_ID(N'dbo.Enrolment', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.Enrolment (
        EnrolmentId INT          IDENTITY(1,1) NOT NULL,
        EmployeeId  INT          NOT NULL,
        CourseId    INT          NOT NULL,
        Status      NVARCHAR(20) NOT NULL,
        EnrolledAt  DATETIME2    NOT NULL CONSTRAINT DF_Enrolment_EnrolledAt DEFAULT SYSUTCDATETIME(),
        CompletedAt DATETIME2    NULL,
        UpdatedAt   DATETIME2    NOT NULL CONSTRAINT DF_Enrolment_UpdatedAt DEFAULT SYSUTCDATETIME(),
        CONSTRAINT PK_Enrolment PRIMARY KEY CLUSTERED (EnrolmentId)
    );
END
GO

-- 9. PendingEmployee (Approval Staging Table before Employee creation)
IF OBJECT_ID(N'dbo.PendingEmployee', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.PendingEmployee (
        RequestId    INT            IDENTITY(1,1) NOT NULL,
        EmployeeCode NVARCHAR(20)   NOT NULL,
        FullName     NVARCHAR(120)  NOT NULL,
        Email        NVARCHAR(150)  NOT NULL,
        PasswordHash NVARCHAR(256)  NOT NULL,
        UserRole     NVARCHAR(20)   NOT NULL,
        RoleId       INT            NOT NULL,
        ManagerId    INT            NULL,
        Status       NVARCHAR(20)   NOT NULL CONSTRAINT DF_PendingEmployee_Status DEFAULT (N'PENDING'),
        RequestedBy  NVARCHAR(80)   NOT NULL,
        ReviewedBy   INT            NULL,
        RequestedAt  DATETIME2      NOT NULL CONSTRAINT DF_PendingEmployee_RequestedAt DEFAULT SYSUTCDATETIME(),
        ReviewedAt   DATETIME2      NULL,
        CONSTRAINT PK_PendingEmployee PRIMARY KEY CLUSTERED (RequestId)
    );
END
GO
