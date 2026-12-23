/* ============================================================================
   Script: 06_transaction_examples.sql
   Purpose: Demonstrate atomic SERIALIZABLE stock reservation and rollback.
   Execution Order: 6 of 8
   ============================================================================ */

USE AgroMarketDB;
GO

SET TRANSACTION ISOLATION LEVEL SERIALIZABLE;
BEGIN TRANSACTION;

DECLARE @OrderId INT = 2;
DECLARE @BatchId INT = 1;
DECLARE @Qty DECIMAL(10,2) = 5.00;
DECLARE @UnitPrice DECIMAL(10,2) = 40.00;

BEGIN TRY
    -- 1. Lock and reserve stock atomically
    UPDATE dbo.Inventory WITH (UPDLOCK, HOLDLOCK)
    SET available_quantity = available_quantity - @Qty,
        reserved_quantity  = ISNULL(reserved_quantity, 0) + @Qty,
        last_updated       = SYSDATETIME()
    WHERE batch_id = @BatchId
      AND available_quantity >= @Qty;

    IF @@ROWCOUNT = 0
        THROW 50001, 'Insufficient available stock for requested batch.', 1;

    -- 2. Insert OrderItem (subtotal computed automatically by SQL Server)
    INSERT INTO dbo.OrderItem (order_id, batch_id, quantity, unit_price)
    VALUES (@OrderId, @BatchId, @Qty, @UnitPrice);

    -- 3. Update Order header total
    UPDATE dbo.Orders
    SET total_amount = ISNULL(total_amount, 0) + (@Qty * @UnitPrice)
    WHERE order_id = @OrderId;

    -- Example rolls back so sample script is safe to execute repeatedly
    ROLLBACK TRANSACTION;
    PRINT 'Transaction verified and rolled back cleanly.';
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
    THROW;
END CATCH;
GO
