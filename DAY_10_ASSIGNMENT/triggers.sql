/*
DAY 10 - SET 1: RETAIL PRICE CHANGE AUDIT
SQL Server 2025
WARNING: This setup script drops and recreates its demo tables.
Run only in a dedicated practice database.
*/
DROP TABLE IF EXISTS dbo.price_reject_log;
DROP TABLE IF EXISTS dbo.price_audit;
DROP TABLE IF EXISTS dbo.product_price;
GO

CREATE TABLE dbo.product_price (
    product_id INT NOT NULL PRIMARY KEY,
    product_name NVARCHAR(100) NOT NULL,
    cost_price DECIMAL(10,2) NOT NULL,
    price DECIMAL(10,2) NOT NULL,
    CONSTRAINT CK_product_price_positive
        CHECK (price > 0 AND cost_price > 0)
);
CREATE TABLE dbo.price_audit (
    audit_id INT IDENTITY(1,1) PRIMARY KEY,
    product_id INT NOT NULL,
    old_price DECIMAL(10,2) NOT NULL,
    new_price DECIMAL(10,2) NOT NULL,
    changed_by SYSNAME NOT NULL DEFAULT ORIGINAL_LOGIN(),
    changed_at DATETIME2(3) NOT NULL DEFAULT SYSDATETIME()
);
CREATE TABLE dbo.price_reject_log (
    reject_id INT IDENTITY(1,1) PRIMARY KEY,
    product_id INT NOT NULL,
    attempted_price DECIMAL(10,2) NOT NULL,
    cost_price DECIMAL(10,2) NOT NULL,
    attempted_by SYSNAME NOT NULL DEFAULT ORIGINAL_LOGIN(),
    attempted_at DATETIME2(3) NOT NULL DEFAULT SYSDATETIME()
);
GO

DENY UPDATE, DELETE ON dbo.price_audit TO public;
DENY UPDATE, DELETE ON dbo.price_reject_log TO public;
GO

-- Task 1: AFTER UPDATE audit trigger. Set-based and multi-row safe.
CREATE OR ALTER TRIGGER dbo.trg_product_price_audit
ON dbo.product_price
AFTER UPDATE
AS
BEGIN
    SET NOCOUNT ON;
    IF NOT UPDATE(price) RETURN;

    INSERT dbo.price_audit
        (product_id, old_price, new_price, changed_by, changed_at)
    SELECT i.product_id, d.price, i.price, ORIGINAL_LOGIN(), SYSDATETIME()
    FROM inserted AS i
    INNER JOIN deleted AS d ON d.product_id = i.product_id
    WHERE i.price <> d.price;
END;
GO

-- Task 2: INSTEAD OF UPDATE trigger. Reject below-cost prices and log attempts.
CREATE OR ALTER TRIGGER dbo.trg_product_price_block_below_cost
ON dbo.product_price
INSTEAD OF UPDATE
AS
BEGIN
    SET NOCOUNT ON;

    INSERT dbo.price_reject_log
        (product_id, attempted_price, cost_price, attempted_by, attempted_at)
    SELECT i.product_id, i.price, i.cost_price, ORIGINAL_LOGIN(), SYSDATETIME()
    FROM inserted AS i
    WHERE i.price < i.cost_price;

    DECLARE @rejected INT = @@ROWCOUNT;

    -- Valid rows are applied; this UPDATE fires the AFTER audit trigger.
    UPDATE p
    SET p.product_name = i.product_name,
        p.cost_price = i.cost_price,
        p.price = i.price
    FROM dbo.product_price AS p
    INNER JOIN inserted AS i ON i.product_id = p.product_id
    WHERE i.price >= i.cost_price;

    -- Severity 10 informational message preserves the rejection log.
    IF @rejected > 0
        RAISERROR('%d row(s) rejected: price below cost. See price_reject_log.',
                  10, 1, @rejected);
END;
GO
