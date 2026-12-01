/*
    DAY 09 – SET 02: INSURANCE PREMIUM PROCESSING
    Database: Microsoft SQL Server
    Prerequisite tables: Policy, Customer, Claims, PolicyAudit
*/

-- QN1: View – Policies Due in 30 Days

CREATE OR ALTER VIEW dbo.vw_policy_due
AS
SELECT
    p.PolicyID,
    p.CustomerID,
    c.CustomerName,
    c.Email,
    p.PolicyType,
    p.PremiumAmount,
    p.ExpiryDate,
    p.PolicyStatus
FROM dbo.Policy AS p
INNER JOIN dbo.Customer AS c
    ON p.CustomerID = c.CustomerID
WHERE p.ExpiryDate BETWEEN GETDATE()
                       AND DATEADD(DAY, 30, GETDATE());
GO


-- QN2: Stored Procedure – Renew Policy

CREATE OR ALTER PROCEDURE dbo.usp_RenewPolicy
    @PolicyID INT
AS
BEGIN
    SET NOCOUNT ON;

    BEGIN TRY
        BEGIN TRANSACTION;

        IF NOT EXISTS
        (
            SELECT 1
            FROM dbo.Policy
            WHERE PolicyID = @PolicyID
              AND PolicyStatus = 'Active'
        )
        BEGIN
            THROW 50001, 'Policy is not active', 1;
        END;

        IF EXISTS
        (
            SELECT 1
            FROM dbo.Claims
            WHERE PolicyID = @PolicyID
              AND ClaimStatus = 'Pending'
        )
        BEGIN
            THROW 50002, 'Policy has pending claims', 1;
        END;

        UPDATE dbo.Policy
        SET
            PremiumAmount = PremiumAmount * 1.10,
            ExpiryDate = DATEADD(YEAR, 1, ExpiryDate)
        WHERE PolicyID = @PolicyID;

        INSERT INTO dbo.PolicyAudit (PolicyID, Action, AuditDate)
        VALUES (@PolicyID, 'Policy Renewed', GETDATE());

        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF XACT_STATE() <> 0
            ROLLBACK TRANSACTION;

        THROW;
    END CATCH;
END;
GO


-- QN3: Scalar Function – Premium with No-Claim Discount

CREATE OR ALTER FUNCTION dbo.fn_PremiumWithNoClaimDiscount
(
    @PolicyID INT
)
RETURNS DECIMAL(10, 2)
AS
BEGIN
    DECLARE @Premium DECIMAL(10, 2);

    SELECT @Premium = PremiumAmount
    FROM dbo.Policy
    WHERE PolicyID = @PolicyID;

    IF EXISTS
    (
        SELECT 1
        FROM dbo.Claims
        WHERE PolicyID = @PolicyID
    )
        RETURN @Premium;

    RETURN @Premium * 0.90;
END;
GO


-- QN4: Cursor Procedure – Mark Lapsed Premium Policies

CREATE OR ALTER PROCEDURE dbo.UpdateLapsedPolicies
AS
BEGIN
    SET NOCOUNT ON;

    DECLARE @PolicyID INT;

    DECLARE policy_cursor CURSOR LOCAL FAST_FORWARD FOR
        SELECT PolicyID
        FROM dbo.Policy
        WHERE PremiumDueDate < GETDATE()
          AND PolicyStatus = 'Active';

    OPEN policy_cursor;
    FETCH NEXT FROM policy_cursor INTO @PolicyID;

    WHILE @@FETCH_STATUS = 0
    BEGIN
        UPDATE dbo.Policy
        SET PolicyStatus = 'Lapsed'
        WHERE PolicyID = @PolicyID;

        INSERT INTO dbo.PolicyAudit (PolicyID, Action, AuditDate)
        VALUES (@PolicyID, 'Policy Lapsed', GETDATE());

        FETCH NEXT FROM policy_cursor INTO @PolicyID;
    END;

    CLOSE policy_cursor;
    DEALLOCATE policy_cursor;
END;
GO


-- Optional execution examples (run only after confirming your schema/data)

-- SELECT * FROM dbo.vw_policy_due;
-- SELECT dbo.fn_PremiumWithNoClaimDiscount(1) AS PremiumAfterDiscount;
-- EXEC dbo.usp_RenewPolicy @PolicyID = 1;
-- EXEC dbo.UpdateLapsedPolicies;
