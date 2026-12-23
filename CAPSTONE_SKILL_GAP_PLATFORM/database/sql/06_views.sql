/* ============================================================================
   Script: 06_views.sql
   Purpose: Create reporting views for course seat availability and
            employee-to-role skill-gap analysis.
   Execution Order: 6 of 10
   ============================================================================ */

USE SkillGapDB;
GO

/* --------------------------------------------------------------------------
   View 1: dbo.vw_CourseAvailability
   Purpose: Dynamically computes seat occupancy, waitlists, completions, and
            available seats without denormalizing Course.
   -------------------------------------------------------------------------- */
CREATE OR ALTER VIEW dbo.vw_CourseAvailability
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
GROUP BY
    c.CourseId,
    c.CourseCode,
    c.Title,
    c.Capacity,
    c.IsActive;
GO

/* --------------------------------------------------------------------------
   View 2: dbo.vw_EmployeeTargetRoleSkillGap
   Purpose: Compares every employee's current skill level (0 if missing)
            against every target role's required skill level, clamping
            negative gaps to 0 per FR3.
   -------------------------------------------------------------------------- */
CREATE OR ALTER VIEW dbo.vw_EmployeeTargetRoleSkillGap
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
    CASE
        WHEN es.EmployeeSkillId IS NULL THEN 1
        ELSE 0
    END AS IsMissingSkill
FROM dbo.Employee AS emp
INNER JOIN dbo.Role AS currRole
    ON emp.RoleId = currRole.RoleId
CROSS JOIN dbo.Role AS targetRole
INNER JOIN dbo.RoleSkillRequirement AS rsr
    ON targetRole.RoleId = rsr.RoleId
INNER JOIN dbo.Skill AS s
    ON rsr.SkillId = s.SkillId
LEFT JOIN dbo.EmployeeSkill AS es
    ON emp.EmployeeId = es.EmployeeId
   AND rsr.SkillId = es.SkillId;
GO
