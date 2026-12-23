/* ============================================================================
   Script: 08_transaction_examples.sql
   Purpose: Demonstrate explicit SQL Server transactions (COMMIT and ROLLBACK),
            locking against overbooking, atomic course completion + skill
            upgrade, and FIFO waitlist promotion.
   Execution Order: 8 of 10
   Note: Each demo leaves SkillGapDB consistent and repeatable.
   ============================================================================ */

USE SkillGapDB;
GO

/* ==========================================================================
   DEMO A: Course Enrolment Transaction (Capacity Check + COMMIT)
   Business Rules: BR1 (Waitlist when full), BR2 (No duplicate enrolment)
   ========================================================================== */
BEGIN TRY
    SET TRANSACTION ISOLATION LEVEL SERIALIZABLE;
    BEGIN TRANSACTION;

    DECLARE @DemoEmpId INT = (SELECT EmployeeId FROM dbo.Employee WHERE EmployeeCode = N'EMP-101');
    DECLARE @DemoCourseId INT = (SELECT CourseId FROM dbo.Course WHERE CourseCode = N'CRS-102'); -- Capacity 2, currently FULL

    IF EXISTS (
        SELECT 1
        FROM dbo.Enrolment WITH (UPDLOCK, HOLDLOCK)
        WHERE EmployeeId = @DemoEmpId AND CourseId = @DemoCourseId
    )
    BEGIN
        PRINT 'DEMO A skipped: EMP-101 already has an enrolment record for CRS-102.';
        ROLLBACK TRANSACTION;
    END
    ELSE
    BEGIN
        DECLARE @Capacity INT;
        DECLARE @ActiveCount INT;

        SELECT @Capacity = Capacity
        FROM dbo.Course WITH (UPDLOCK, HOLDLOCK)
        WHERE CourseId = @DemoCourseId;

        SELECT @ActiveCount = COUNT(*)
        FROM dbo.Enrolment WITH (UPDLOCK, HOLDLOCK)
        WHERE CourseId = @DemoCourseId AND Status = N'ENROLLED';

        DECLARE @NewStatus NVARCHAR(20) =
            CASE WHEN @ActiveCount < @Capacity THEN N'ENROLLED' ELSE N'WAITLISTED' END;

        INSERT INTO dbo.Enrolment (EmployeeId, CourseId, Status)
        VALUES (@DemoEmpId, @DemoCourseId, @NewStatus);

        COMMIT TRANSACTION;
        PRINT 'DEMO A COMMITTED: EMP-101 inserted into CRS-102 with status ' + @NewStatus;

        -- Clean up demo row so seed data remains repeatable
        DELETE FROM dbo.Enrolment WHERE EmployeeId = @DemoEmpId AND CourseId = @DemoCourseId;
    END
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
    PRINT 'DEMO A ROLLED BACK: ' + ERROR_MESSAGE();
END CATCH;
SET TRANSACTION ISOLATION LEVEL READ COMMITTED;
GO

/* ==========================================================================
   DEMO B: Atomic Course Completion + Skill Upgrade (Multi-Table COMMIT)
   Business Rule: BR3 (Skill increases only on completion), BR4 (Max level 5)
   ========================================================================== */
BEGIN TRY
    BEGIN TRANSACTION;

    DECLARE @EmpId INT = (SELECT EmployeeId FROM dbo.Employee WHERE EmployeeCode = N'EMP-107');
    DECLARE @CourseId INT = (SELECT CourseId FROM dbo.Course WHERE CourseCode = N'CRS-103'); -- ENROLLED, teaches MongoDB & Data Modeling

    DECLARE @PrevEnrolStatus NVARCHAR(20) = (
        SELECT Status FROM dbo.Enrolment WHERE EmployeeId = @EmpId AND CourseId = @CourseId
    );

    IF @PrevEnrolStatus = N'ENROLLED'
    BEGIN
        -- Step 1: Mark enrolment COMPLETED
        UPDATE dbo.Enrolment
        SET Status = N'COMPLETED',
            CompletedAt = SYSUTCDATETIME(),
            UpdatedAt = SYSUTCDATETIME()
        WHERE EmployeeId = @EmpId AND CourseId = @CourseId;

        -- Step 2: Increment or insert mapped skills (capped at 5)
        MERGE dbo.EmployeeSkill AS target
        USING (
            SELECT @EmpId AS EmployeeId, cs.SkillId
            FROM dbo.CourseSkill AS cs
            WHERE cs.CourseId = @CourseId
        ) AS src
        ON target.EmployeeId = src.EmployeeId AND target.SkillId = src.SkillId
        WHEN MATCHED THEN
            UPDATE SET
                CurrentLevel = CASE WHEN target.CurrentLevel < 5 THEN target.CurrentLevel + 1 ELSE 5 END,
                LastUpdated  = SYSUTCDATETIME()
        WHEN NOT MATCHED THEN
            INSERT (EmployeeId, SkillId, CurrentLevel, LastUpdated)
            VALUES (src.EmployeeId, src.SkillId, 1, SYSUTCDATETIME());

        COMMIT TRANSACTION;
        PRINT 'DEMO B COMMITTED: Course completion and skill updates succeeded atomically.';

        -- Restore EMP-107 CRS-103 demo state so seed data stays intact for Python walkthroughs
        DELETE es
        FROM dbo.EmployeeSkill AS es
        INNER JOIN dbo.CourseSkill AS cs ON es.SkillId = cs.SkillId
        WHERE es.EmployeeId = @EmpId AND cs.CourseId = @CourseId;

        UPDATE dbo.Enrolment
        SET Status = N'ENROLLED', CompletedAt = NULL, UpdatedAt = SYSUTCDATETIME()
        WHERE EmployeeId = @EmpId AND CourseId = @CourseId;
    END
    ELSE
    BEGIN
        ROLLBACK TRANSACTION;
        PRINT 'DEMO B skipped: Enrolment is not in ENROLLED status.';
    END
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
    PRINT 'DEMO B ROLLED BACK: ' + ERROR_MESSAGE();
END CATCH;
GO

/* ==========================================================================
   DEMO C: Intentional Failure & ROLLBACK Demonstration
   Purpose: Proves that if Step 2 (skill update) violates CHECK (1..5),
            Step 1 (enrolment status change) is ALSO rolled back cleanly.
   ========================================================================== */
BEGIN TRY
    BEGIN TRANSACTION;

    DECLARE @FailEmpId INT = (SELECT EmployeeId FROM dbo.Employee WHERE EmployeeCode = N'EMP-104');
    DECLARE @FailCourseId INT = (SELECT CourseId FROM dbo.Course WHERE CourseCode = N'CRS-104');
    DECLARE @PytestSkillId INT = (SELECT SkillId FROM dbo.Skill WHERE SkillName = N'Unit Testing with pytest');

    -- Step 1: Valid update
    UPDATE dbo.Enrolment
    SET Status = N'COMPLETED',
        CompletedAt = SYSUTCDATETIME()
    WHERE EmployeeId = @FailEmpId AND CourseId = @FailCourseId;

    -- Step 2: Invalid update (Level 6 violates CK_EmployeeSkill_CurrentLevel 1..5)
    INSERT INTO dbo.EmployeeSkill (EmployeeId, SkillId, CurrentLevel)
    VALUES (@FailEmpId, @PytestSkillId, 6);

    COMMIT TRANSACTION;
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0
    BEGIN
        ROLLBACK TRANSACTION;
        PRINT 'DEMO C ROLLED BACK AS EXPECTED (both Enrolment & EmployeeSkill reverted): ' + ERROR_MESSAGE();
    END
END CATCH;

-- Verify EMP-104 CRS-104 remained ENROLLED (not COMPLETED)
SELECT e.EmployeeCode, c.CourseCode, en.Status
FROM dbo.Enrolment AS en
INNER JOIN dbo.Employee AS e ON en.EmployeeId = e.EmployeeId
INNER JOIN dbo.Course AS c   ON en.CourseId = c.CourseId
WHERE e.EmployeeCode = N'EMP-104' AND c.CourseCode = N'CRS-104';
GO
