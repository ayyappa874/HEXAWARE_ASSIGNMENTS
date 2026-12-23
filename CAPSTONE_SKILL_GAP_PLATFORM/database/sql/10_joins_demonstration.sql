/* ============================================================================
   Script: 10_joins_demonstration.sql
   Purpose: Business-driven SQL joins demonstration covering all 10 required
            join/query techniques against SkillGapDB.
   Execution Order: 10 of 10
   ============================================================================ */

USE SkillGapDB;
GO

/* --------------------------------------------------------------------------
   1. INNER JOIN
   Business Purpose: List active employees with their assigned organizational
                     roles for HR and L&D directory visibility.
   -------------------------------------------------------------------------- */
SELECT
    e.EmployeeCode,
    e.FullName,
    e.UserRole,
    r.RoleName AS AssignedRole
FROM dbo.Employee AS e
INNER JOIN dbo.Role AS r
    ON e.RoleId = r.RoleId
ORDER BY e.EmployeeCode;
GO

/* --------------------------------------------------------------------------
   2. LEFT JOIN
   Business Purpose: Audit ALL employees and their recorded skills, ensuring
                     employees with zero skills (e.g., EMP-101) are still
                     surfaced for onboarding follow-up.
   -------------------------------------------------------------------------- */
SELECT
    e.EmployeeCode,
    e.FullName,
    ISNULL(s.SkillName, N'[No Skills Recorded]') AS SkillName,
    ISNULL(es.CurrentLevel, 0) AS CurrentLevel
FROM dbo.Employee AS e
LEFT JOIN dbo.EmployeeSkill AS es
    ON e.EmployeeId = es.EmployeeId
LEFT JOIN dbo.Skill AS s
    ON es.SkillId = s.SkillId
ORDER BY e.EmployeeCode, s.SkillName;
GO

/* --------------------------------------------------------------------------
   3. RIGHT JOIN
   Business Purpose: Review ALL catalog skills against role requirements so L&D
                     can identify newly added skills (e.g., Agile Project
                     Delivery) not yet mapped to any role.
   -------------------------------------------------------------------------- */
SELECT
    s.SkillName,
    s.Category,
    ISNULL(r.RoleName, N'[Unmapped to Any Role]') AS RequiringRole,
    rsr.RequiredLevel
FROM dbo.RoleSkillRequirement AS rsr
INNER JOIN dbo.Role AS r
    ON rsr.RoleId = r.RoleId
RIGHT JOIN dbo.Skill AS s
    ON rsr.SkillId = s.SkillId
ORDER BY s.SkillName, r.RoleName;
GO

/* --------------------------------------------------------------------------
   4. FULL OUTER JOIN
   Business Purpose: Reconcile all organizational skills against employee skill
                     profiles to spot both unassessed skills and any orphaned
                     assessments in a single view.
   -------------------------------------------------------------------------- */
SELECT
    ISNULL(s.SkillName, N'[Missing Skill]') AS CatalogSkill,
    e.EmployeeCode,
    e.FullName,
    es.CurrentLevel
FROM dbo.Skill AS s
FULL OUTER JOIN dbo.EmployeeSkill AS es
    ON s.SkillId = es.SkillId
LEFT JOIN dbo.Employee AS e
    ON es.EmployeeId = e.EmployeeId
ORDER BY CatalogSkill, e.EmployeeCode;
GO

/* --------------------------------------------------------------------------
   5. SELF JOIN
   Business Purpose: Build the reporting hierarchy so managers (Vikram, Priya)
                     and L&D can view which employees belong to each manager.
   -------------------------------------------------------------------------- */
SELECT
    emp.EmployeeCode AS EmployeeCode,
    emp.FullName AS EmployeeName,
    r.RoleName AS EmployeeRole,
    ISNULL(mgr.EmployeeCode, N'TOP_LEVEL') AS ManagerCode,
    ISNULL(mgr.FullName, N'No Direct Manager') AS ManagerName
FROM dbo.Employee AS emp
INNER JOIN dbo.Role AS r
    ON emp.RoleId = r.RoleId
LEFT JOIN dbo.Employee AS mgr
    ON emp.ManagerId = mgr.EmployeeId
ORDER BY ManagerCode, emp.EmployeeCode;
GO

/* --------------------------------------------------------------------------
   6. MULTIPLE-TABLE JOINS (5 Tables)
   Business Purpose: Show employee enrolments alongside course details and the
                     target skills taught by each enrolled course.
   -------------------------------------------------------------------------- */
SELECT
    emp.EmployeeCode,
    emp.FullName,
    c.CourseCode,
    c.Title AS CourseTitle,
    en.Status,
    en.EnrolledAt,
    s.SkillName AS SkillTaught
FROM dbo.Enrolment AS en
INNER JOIN dbo.Employee AS emp
    ON en.EmployeeId = emp.EmployeeId
INNER JOIN dbo.Course AS c
    ON en.CourseId = c.CourseId
INNER JOIN dbo.CourseSkill AS cs
    ON c.CourseId = cs.CourseId
INNER JOIN dbo.Skill AS s
    ON cs.SkillId = s.SkillId
ORDER BY emp.EmployeeCode, c.CourseCode, s.SkillName;
GO

/* --------------------------------------------------------------------------
   7. GROUP BY, HAVING & 8. AGGREGATE FUNCTIONS
   Business Purpose (7a): Identify courses that currently have waitlisted
                          learners so L&D can consider opening extra capacity.
   -------------------------------------------------------------------------- */
SELECT
    c.CourseCode,
    c.Title,
    c.Capacity,
    SUM(CASE WHEN en.Status = N'ENROLLED'   THEN 1 ELSE 0 END) AS ActiveSeatsUsed,
    SUM(CASE WHEN en.Status = N'WAITLISTED' THEN 1 ELSE 0 END) AS WaitlistCount,
    MIN(CASE WHEN en.Status = N'WAITLISTED' THEN en.EnrolledAt END) AS EarliestWaitlistDate
FROM dbo.Course AS c
INNER JOIN dbo.Enrolment AS en
    ON c.CourseId = en.CourseId
GROUP BY c.CourseId, c.CourseCode, c.Title, c.Capacity
HAVING SUM(CASE WHEN en.Status = N'WAITLISTED' THEN 1 ELSE 0 END) > 0
ORDER BY WaitlistCount DESC;
GO

/* Business Purpose (7b): Course completion statistics and most required skills */
SELECT
    c.CourseCode,
    c.Title,
    COUNT(en.EnrolmentId) AS TotalEnrolments,
    SUM(CASE WHEN en.Status = N'COMPLETED' THEN 1 ELSE 0 END) AS CompletedCount,
    c.Capacity - SUM(CASE WHEN en.Status = N'ENROLLED' THEN 1 ELSE 0 END) AS AvailableSeats
FROM dbo.Course AS c
LEFT JOIN dbo.Enrolment AS en
    ON c.CourseId = en.CourseId
GROUP BY c.CourseId, c.CourseCode, c.Title, c.Capacity
ORDER BY CompletedCount DESC, c.CourseCode;
GO

/* --------------------------------------------------------------------------
   9. SUBQUERIES
   Business Purpose: List courses that still have available seats using a
                     correlated subquery against active ENROLLED counts, and
                     find waitlisted employees ordered by FIFO position.
   -------------------------------------------------------------------------- */
SELECT
    c.CourseCode,
    c.Title,
    c.Capacity,
    c.Capacity - (
        SELECT COUNT(*)
        FROM dbo.Enrolment AS en
        WHERE en.CourseId = c.CourseId
          AND en.Status = N'ENROLLED'
    ) AS AvailableSeats
FROM dbo.Course AS c
WHERE c.IsActive = 1
  AND c.Capacity > (
      SELECT COUNT(*)
      FROM dbo.Enrolment AS en
      WHERE en.CourseId = c.CourseId
        AND en.Status = N'ENROLLED'
  )
ORDER BY AvailableSeats DESC, c.CourseCode;
GO

-- Waitlisted employees in FIFO queue order per course
SELECT
    c.CourseCode,
    c.Title,
    e.EmployeeCode,
    e.FullName,
    en.EnrolledAt,
    ROW_NUMBER() OVER (PARTITION BY en.CourseId ORDER BY en.EnrolledAt ASC, en.EnrolmentId ASC) AS WaitlistPosition
FROM dbo.Enrolment AS en
INNER JOIN dbo.Employee AS e ON en.EmployeeId = e.EmployeeId
INNER JOIN dbo.Course AS c   ON en.CourseId = c.CourseId
WHERE en.Status = N'WAITLISTED'
ORDER BY c.CourseCode, WaitlistPosition;
GO

/* --------------------------------------------------------------------------
   10. COMMON TABLE EXPRESSIONS (CTEs)
   Business Purpose: Compare each employee's current skills against a target
                     role ('Backend Python Engineer'), isolate missing/weak
                     skills, and recommend courses that close those exact gaps.
   -------------------------------------------------------------------------- */
WITH TargetGapCTE AS (
    SELECT
        emp.EmployeeId,
        emp.EmployeeCode,
        emp.FullName,
        currRole.RoleName AS CurrentRole,
        targetRole.RoleName AS TargetRole,
        s.SkillId,
        s.SkillName,
        ISNULL(es.CurrentLevel, 0) AS CurrentLevel,
        rsr.RequiredLevel,
        CASE
            WHEN rsr.RequiredLevel - ISNULL(es.CurrentLevel, 0) > 0
                THEN rsr.RequiredLevel - ISNULL(es.CurrentLevel, 0)
            ELSE 0
        END AS Gap
    FROM dbo.Employee AS emp
    INNER JOIN dbo.Role AS currRole ON emp.RoleId = currRole.RoleId
    INNER JOIN dbo.Role AS targetRole ON targetRole.RoleName = N'Backend Python Engineer'
    INNER JOIN dbo.RoleSkillRequirement AS rsr ON targetRole.RoleId = rsr.RoleId
    INNER JOIN dbo.Skill AS s ON rsr.SkillId = s.SkillId
    LEFT JOIN dbo.EmployeeSkill AS es
        ON emp.EmployeeId = es.EmployeeId
       AND rsr.SkillId = es.SkillId
    WHERE emp.UserRole = N'EMPLOYEE'
)
SELECT
    g.EmployeeCode,
    g.FullName,
    g.CurrentRole,
    g.TargetRole,
    g.SkillName,
    g.CurrentLevel,
    g.RequiredLevel,
    g.Gap,
    CASE WHEN g.CurrentLevel = 0 THEN N'YES' ELSE N'NO' END AS IsMissingSkill,
    c.CourseCode AS RecommendedCourseCode,
    c.Title AS RecommendedCourseTitle
FROM TargetGapCTE AS g
LEFT JOIN dbo.CourseSkill AS cs
    ON g.SkillId = cs.SkillId
LEFT JOIN dbo.Course AS c
    ON cs.CourseId = c.CourseId
   AND c.IsActive = 1
WHERE g.Gap > 0
ORDER BY g.EmployeeCode, g.Gap DESC, g.SkillName, c.CourseCode;
GO
