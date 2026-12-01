/*
    DAY 09 – SET 01: RETAIL ORDER FULFILMENT
    Database: Microsoft SQL Server
    Prerequisite tables: Orders, OrderItems, Products, FollowUp
*/

-- QN1: Views – Order Summary and Low Stock

CREATE OR ALTER VIEW dbo.vw_order_summary
AS
SELECT
    o.OrderID,
    o.CustomerID,
    o.OrderDate,
    o.OrderStatus,
    oi.ProductID,
    oi.Quantity,
    oi.UnitPrice
FROM dbo.Orders AS o
INNER JOIN dbo.OrderItems AS oi
    ON o.OrderID = oi.OrderID;
GO

CREATE OR ALTER VIEW dbo.vw_low_stock
AS
SELECT
    ProductID,
    ProductName,
    StockQuantity
FROM dbo.Products
WHERE StockQuantity < 10
WITH CHECK OPTION;
GO


-- QN2: Stored Procedure – Place Order with Transaction

CREATE OR ALTER PROCEDURE dbo.PlaceOrder
    @CustomerID INT,
    @ProductID INT,
    @Quantity INT,
    @OrderID INT OUTPUT
AS
BEGIN
    SET NOCOUNT ON;

    BEGIN TRY
        BEGIN TRANSACTION;

        IF NOT EXISTS
        (
            SELECT 1
            FROM dbo.Products
            WHERE ProductID = @ProductID
              AND StockQuantity >= @Quantity
        )
        BEGIN
            THROW 50001, 'Insufficient stock', 1;
        END;

        INSERT INTO dbo.Orders (CustomerID, OrderDate, OrderStatus)
        VALUES (@CustomerID, GETDATE(), 'Pending');

        SET @OrderID = CONVERT(INT, SCOPE_IDENTITY());

        INSERT INTO dbo.OrderItems (OrderID, ProductID, Quantity)
        VALUES (@OrderID, @ProductID, @Quantity);

        UPDATE dbo.Products
        SET StockQuantity = StockQuantity - @Quantity
        WHERE ProductID = @ProductID;

        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF XACT_STATE() <> 0
            ROLLBACK TRANSACTION;

        THROW;
    END CATCH;
END;
GO


-- QN3: Scalar Function – Calculate Order Total with 18% Tax

CREATE OR ALTER FUNCTION dbo.fn_OrderTotalWithTax
(
    @OrderID INT
)
RETURNS DECIMAL(10, 2)
AS
BEGIN
    DECLARE @Total DECIMAL(10, 2);

    SELECT @Total = SUM(Quantity * UnitPrice) * 1.18
    FROM dbo.OrderItems
    WHERE OrderID = @OrderID;

    RETURN ISNULL(@Total, 0);
END;
GO


-- QN3: Inline Table-Valued Function – Customer Orders

CREATE OR ALTER FUNCTION dbo.fn_CustomerOrders
(
    @CustomerID INT
)
RETURNS TABLE
AS
RETURN
(
    SELECT
        OrderID,
        OrderDate,
        OrderStatus
    FROM dbo.Orders
    WHERE CustomerID = @CustomerID
);
GO


-- QN4: Cursor Procedure – Create Follow-ups for Older Pending Orders

CREATE OR ALTER PROCEDURE dbo.UpdatePendingOrders
AS
BEGIN
    SET NOCOUNT ON;

    DECLARE @OrderID INT;

    DECLARE order_cursor CURSOR LOCAL FAST_FORWARD FOR
        SELECT OrderID
        FROM dbo.Orders
        WHERE OrderStatus = 'Pending'
          AND OrderDate < DATEADD(DAY, -3, GETDATE());

    OPEN order_cursor;
    FETCH NEXT FROM order_cursor INTO @OrderID;

    WHILE @@FETCH_STATUS = 0
    BEGIN
        INSERT INTO dbo.FollowUp (OrderID, FollowUpDate)
        VALUES (@OrderID, GETDATE());

        FETCH NEXT FROM order_cursor INTO @OrderID;
    END;

    CLOSE order_cursor;
    DEALLOCATE order_cursor;
END;
GO


-- Optional execution examples (run only after confirming your schema/data)

-- SELECT * FROM dbo.vw_order_summary;
-- SELECT * FROM dbo.vw_low_stock;
-- SELECT dbo.fn_OrderTotalWithTax(1) AS OrderTotalWithTax;
-- SELECT * FROM dbo.fn_CustomerOrders(1);
-- EXEC dbo.UpdatePendingOrders;
--
-- DECLARE @NewOrderID INT;
-- EXEC dbo.PlaceOrder
--     @CustomerID = 1,
--     @ProductID = 1,
--     @Quantity = 2,
--     @OrderID = @NewOrderID OUTPUT;
-- SELECT @NewOrderID AS NewOrderID;
