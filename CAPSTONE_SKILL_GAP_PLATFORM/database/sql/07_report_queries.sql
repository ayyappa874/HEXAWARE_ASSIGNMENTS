/* ============================================================================
   Script: 07_report_queries.sql
   Purpose: Implement SQL queries for mandatory reports R1, R2, and R3.
   Execution Order: 7 of 10
   ============================================================================ */

USE SkillGapDB;
GO

/* --------------------------------------------------------------------------
   REPORT R1: Skill Gap per Employee (evaluated against their current role)
   Shows: Employee name, Target role, Skill name, Current level,
          Required level, Individual gap, Total gap score.
   -------------------------------------------------------------------------- */
SELECT
    v.EmployeeCode,
    v.EmployeeName,
    v.TargetRoleName AS TargetRole,
    v.SkillName,
    v.CurrentLevel,
    v.RequiredLevel,
    v.SkillGap AS Gap,
    SUM(v.SkillGap) OVER (PARTITION BY v.EmployeeId, v.TargetRoleId) AS TotalGapScore
FROM dbo.vw_EmployeeTargetRoleSkillGap AS v
WHERE v.TargetRoleId = v.CurrentRoleId
ORDER BY
    TotalGapScore DESC,
    v.EmployeeName ASC,
    v.SkillGap DESC,
    v.SkillName ASC;
GO

/* --------------------------------------------------------------------------
   REPORT R2: Course Completion Rate
   Formula Definition:
     CompletionPercentage = (CompletedEnrolments / TotalEnrolments) * 100.0
     where TotalEnrolments includes all enrolment rows recorded for the course
     (ENROLLED + WAITLISTED + COMPLETED + DROPPED), guarded with NULLIF(..., 0)
     so courses with 0 enrolments safely report 0.00%.
   -------------------------------------------------------------------------- */
SELECT
    v.CourseCode,
    v.Title AS CourseName,
    v.Capacity,
    v.TotalEnrolments,
    v.CompletedEnrolments,
    v.ActiveEnrolments,
    v.WaitlistedEnrolments,
    v.AvailableSeats,
    CAST(
        ISNULL(
            (CAST(v.CompletedEnrolments AS DECIMAL(10, 2)) * 100.0)
            / NULLIF(v.TotalEnrolments, 0),
            0.00
        ) AS DECIMAL(5, 2)
    ) AS CompletionPercentage
FROM dbo.vw_CourseAvailability AS v
ORDER BY
    CompletionPercentage DESC,
    v.TotalEnrolments DESC,
    v.CourseCode ASC;
GO

/* --------------------------------------------------------------------------
   REPORT R3: Most Required Skills Across Roles
   Shows: Skill name, Number of roles requiring the skill,
          Average required proficiency, Ranking (DENSE_RANK).
   -------------------------------------------------------------------------- */
SELECT
    s.SkillName,
    s.Category,
    COUNT(rsr.RoleId) AS RolesRequiringSkill,
    CAST(AVG(CAST(rsr.RequiredLevel AS DECIMAL(5, 2))) AS DECIMAL(5, 2)) AS AvgRequiredProficiency,
    DENSE_RANK() OVER (
        ORDER BY
            COUNT(rsr.RoleId) DESC,
            AVG(CAST(rsr.RequiredLevel AS DECIMAL(5, 2))) DESC,
            s.SkillName ASC
    ) AS SkillRank
FROM dbo.Skill AS s
INNER JOIN dbo.RoleSkillRequirement AS rsr
    ON s.SkillId = rsr.SkillId
GROUP BY
    s.SkillId,
    s.SkillName,
    s.Category
ORDER BY
    SkillRank ASC,
    s.SkillName ASC;
GO
