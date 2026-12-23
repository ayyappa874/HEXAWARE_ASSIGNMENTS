/* ============================================================================
   Script: 04_insert_master_data.sql
   Purpose: Populate master tables (Role, Skill, Employee, Course) with
            realistic enterprise sample data (>= 5 records per master table).
   Execution Order: 4 of 10
   Demo Login Note: All sample employee accounts share the educational demo
                    password 'Learn@123' stored strictly as salted PBKDF2-SHA256
                    hashes (never plaintext).
   ============================================================================ */

USE SkillGapDB;
GO

/* 1. Roles (6 records) */
INSERT INTO dbo.Role (RoleName, Description)
VALUES
    (N'Junior Python Developer',  N'Builds foundational Python modules, SQL queries, and unit tests.'),
    (N'Backend Python Engineer',  N'Designs scalable Python services, relational schemas, REST APIs, and MongoDB integrations.'),
    (N'Data Engineer',            N'Constructs ETL pipelines, relational data models, and NoSQL analytics stores.'),
    (N'Cloud & DevOps Engineer',  N'Manages CI/CD automation, cloud deployments, and database reliability.'),
    (N'Engineering Manager',      N'Leads engineering squads, oversees skill growth, and guides technical delivery.'),
    (N'L&D Specialist',           N'Curates upskilling programs, tracks completion rates, and manages training cohorts.');
GO

/* 2. Skills (9 records) */
INSERT INTO dbo.Skill (SkillName, Category, Description)
VALUES
    (N'Python Programming',            N'Programming',       N'Core Python OOP, ABCs, type hints, and clean modular design.'),
    (N'SQL Server & T-SQL',            N'Database',          N'Relational querying, joins, views, constraints, and transactions.'),
    (N'MongoDB & NoSQL',               N'Database',          N'Document modeling, indexing, and aggregation pipelines.'),
    (N'REST API Design',               N'Backend',           N'HTTP semantics, contract validation, and service architecture.'),
    (N'Unit Testing with pytest',      N'Quality Assurance', N'Fixtures, assertions, mocking, and integration test isolation.'),
    (N'Data Modeling & Normalization', N'Database',          N'ER modeling, 3NF normalization, and referential integrity.'),
    (N'Git & CI/CD',                   N'DevOps',            N'Branching workflows, pull requests, and automated build pipelines.'),
    (N'Cloud Architecture Basics',     N'Cloud',             N'Cloud compute, networking, and managed database services.'),
    (N'Agile Project Delivery',        N'Methodology',       N'Sprint planning, backlog refinement, and iterative delivery.');
GO

/* 3. Employees (7 records: 1 LD_ADMIN, 2 MANAGER, 4 EMPLOYEE) */
DECLARE @RoleJunior   INT = (SELECT RoleId FROM dbo.Role WHERE RoleName = N'Junior Python Developer');
DECLARE @RoleBackend  INT = (SELECT RoleId FROM dbo.Role WHERE RoleName = N'Backend Python Engineer');
DECLARE @RoleData     INT = (SELECT RoleId FROM dbo.Role WHERE RoleName = N'Data Engineer');
DECLARE @RoleCloud    INT = (SELECT RoleId FROM dbo.Role WHERE RoleName = N'Cloud & DevOps Engineer');
DECLARE @RoleManager  INT = (SELECT RoleId FROM dbo.Role WHERE RoleName = N'Engineering Manager');
DECLARE @RoleLD       INT = (SELECT RoleId FROM dbo.Role WHERE RoleName = N'L&D Specialist');

-- Top-level L&D Admin & Managers first (ManagerId NULL or referencing top-level)
INSERT INTO dbo.Employee (EmployeeCode, FullName, Email, PasswordHash, UserRole, RoleId, ManagerId)
VALUES
    (N'EMP-101', N'Ayyappa',         N'ayyappa874@gmail.com',
     N'pbkdf2_sha256$100000$f541f4f26280dc2a700ebe31a845d17f$1bc89358de76830ed167619cfec7633921a11b663999095439e7be79f30bbfb0',
     N'LD_ADMIN', @RoleLD, NULL),
    (N'EMP-102', N'Vikram Nair',     N'vikram.nair@skillgap.local',
     N'pbkdf2_sha256$100000$52ea5943072b2d62c808b58de67c4e5c$b3c45d8a34aac1e0ce7a21613b16b8378213c3f3b86ac63f8d04a036709c8fb0',
     N'MANAGER', @RoleManager, NULL),
    (N'EMP-103', N'Priya Kulkarni',  N'priya.kulkarni@skillgap.local',
     N'pbkdf2_sha256$100000$fb4655a7d082dc8c0ca0de602d3df9e9$4ad6ca3ec2da38300d2beac16ead40ee262ef0becd4e37f85d4e1b80b2b54f59',
     N'MANAGER', @RoleManager, NULL);

DECLARE @MgrVikram INT = (SELECT EmployeeId FROM dbo.Employee WHERE EmployeeCode = N'EMP-102');
DECLARE @MgrPriya  INT = (SELECT EmployeeId FROM dbo.Employee WHERE EmployeeCode = N'EMP-103');

-- Individual Contributors reporting to Managers
INSERT INTO dbo.Employee (EmployeeCode, FullName, Email, PasswordHash, UserRole, RoleId, ManagerId)
VALUES
    (N'EMP-104', N'Rohan Verma',     N'rohan.verma@skillgap.local',
     N'pbkdf2_sha256$100000$3dffa72509d699f6839b5b9e2924d6f1$69a67303b244d8b5d294cacc9723efee86d9aedd7efeb5d8f62d2d5019efc039',
     N'EMPLOYEE', @RoleJunior, @MgrVikram),
    (N'EMP-105', N'Meera Iyer',      N'meera.iyer@skillgap.local',
     N'pbkdf2_sha256$100000$65ed98de6724d18039d72bb96a06c709$3b40ed515a8364c551ecda0937a480dd78d24f7cb7713c85afc80b1360f93f15',
     N'EMPLOYEE', @RoleBackend, @MgrVikram),
    (N'EMP-106', N'Arjun Deshmukh',  N'arjun.deshmukh@skillgap.local',
     N'pbkdf2_sha256$100000$afcaf1543d31569baa7be84a9deab56b$6523b77741bd41326a0b4277f79d12b7d8a7f312b3abea7e6ed38eb838fba928',
     N'EMPLOYEE', @RoleData, @MgrPriya),
    (N'EMP-107', N'Sneha Reddy',     N'sneha.reddy@skillgap.local',
     N'pbkdf2_sha256$100000$3f5d7a7fe1555d419aba9c7b2903b936$42bbd90a84c7177ed33e94853adf9a0c5158a9c3f83dd39f6465f35c565bea00',
     N'EMPLOYEE', @RoleCloud, @MgrPriya);
GO

/* 4. Courses (6 records) */
INSERT INTO dbo.Course (CourseCode, Title, Description, Capacity)
VALUES
    (N'CRS-101', N'Enterprise Python & OOP Mastery',     N'Deep dive into OOP, ABCs, layered architecture, and type hints.', 3),
    (N'CRS-102', N'SQL Server 3NF & Advanced Joins',     N'Hands-on relational modeling, joins, views, and transaction locking.', 2),
    (N'CRS-103', N'MongoDB Aggregation & Indexing',      N'Document schema design, PyMongo CRUD, and aggregation pipelines.', 3),
    (N'CRS-104', N'Test-Driven Python with pytest',      N'Unit testing, fixtures, mocking, and database test isolation.', 3),
    (N'CRS-105', N'Building Scalable REST APIs',         N'API contracts, validation, error handling, and service boundaries.', 4),
    (N'CRS-106', N'Cloud Foundations & CI/CD Pipelines', N'Git workflows, CI/CD automation, and cloud infrastructure basics.', 2);
GO
