/* ============================================================================
   Script: 04_views.sql
   Purpose: Create analytical R1-R3 reporting views for AgroMarket Intelligence.
   Execution Order: 4 of 8
   ============================================================================ */

USE AgroMarketDB;
GO

/* R1: Farmer Revenue & Sales Performance */
CREATE OR ALTER VIEW dbo.vw_FarmerSalesPerformance
AS
SELECT
    f.farmer_id,
    f.farmer_name,
    COUNT(DISTINCT p.produce_id) AS produce_count,
    COUNT(DISTINCT hb.batch_id)  AS batch_count,
    ISNULL(SUM(CASE WHEN o.order_status <> N'Cancelled' THEN oi.quantity ELSE 0 END), 0) AS total_quantity_sold,
    ISNULL(SUM(CASE WHEN o.order_status <> N'Cancelled' THEN oi.subtotal ELSE 0 END), 0) AS total_revenue
FROM dbo.Farmer AS f
LEFT JOIN dbo.Produce AS p ON f.farmer_id = p.farmer_id
LEFT JOIN dbo.HarvestBatch AS hb ON p.produce_id = hb.produce_id
LEFT JOIN dbo.OrderItem AS oi ON hb.batch_id = oi.batch_id
LEFT JOIN dbo.Orders AS o ON oi.order_id = o.order_id
GROUP BY f.farmer_id, f.farmer_name;
GO

/* R2: Batch Inventory & Expiry Risk */
CREATE OR ALTER VIEW dbo.vw_BatchInventoryStatus
AS
SELECT
    hb.batch_id,
    p.produce_name,
    f.farmer_name,
    hb.quantity AS batch_quantity,
    ISNULL(i.available_quantity, 0) AS available_quantity,
    ISNULL(i.reserved_quantity, 0)  AS reserved_quantity,
    CAST(
        CASE
            WHEN hb.quantity > 0
                THEN (ISNULL(i.reserved_quantity, 0) * 100.0) / hb.quantity
            ELSE 0
        END AS DECIMAL(6,2)
    ) AS utilization_pct,
    hb.expected_expiry_date,
    CASE
        WHEN hb.expected_expiry_date IS NOT NULL
            THEN DATEDIFF(DAY, CAST(SYSDATETIME() AS DATE), hb.expected_expiry_date)
        ELSE NULL
    END AS days_to_expiry,
    hb.batch_status,
    CASE
        WHEN hb.expected_expiry_date IS NOT NULL
             AND DATEDIFF(DAY, CAST(SYSDATETIME() AS DATE), hb.expected_expiry_date) <= 2
             AND ISNULL(i.available_quantity, 0) > 0
            THEN N'HIGH'
        WHEN hb.expected_expiry_date IS NOT NULL
             AND DATEDIFF(DAY, CAST(SYSDATETIME() AS DATE), hb.expected_expiry_date) <= 5
             AND ISNULL(i.available_quantity, 0) > 0
            THEN N'MEDIUM'
        ELSE N'LOW'
    END AS risk_level
FROM dbo.HarvestBatch AS hb
INNER JOIN dbo.Produce AS p ON hb.produce_id = p.produce_id
INNER JOIN dbo.Farmer AS f ON p.farmer_id = f.farmer_id
LEFT JOIN dbo.Inventory AS i ON hb.batch_id = i.batch_id;
GO

/* R3: Top Produce Demand Ranking */
CREATE OR ALTER VIEW dbo.vw_TopProduceDemand
AS
SELECT
    DENSE_RANK() OVER (ORDER BY ISNULL(SUM(oi.subtotal), 0) DESC, p.produce_name ASC) AS demand_rank,
    p.produce_id,
    p.produce_name,
    p.category,
    COUNT(oi.item_id) AS order_lines_count,
    ISNULL(SUM(oi.quantity), 0) AS total_units_ordered,
    CAST(ISNULL(AVG(oi.unit_price), 0) AS DECIMAL(10,2)) AS avg_unit_price,
    CAST(ISNULL(SUM(oi.subtotal), 0) AS DECIMAL(12,2)) AS gross_sales_value
FROM dbo.Produce AS p
LEFT JOIN dbo.HarvestBatch AS hb ON p.produce_id = hb.produce_id
LEFT JOIN dbo.OrderItem AS oi ON hb.batch_id = oi.batch_id
LEFT JOIN dbo.Orders AS o ON oi.order_id = o.order_id AND o.order_status <> N'Cancelled'
GROUP BY p.produce_id, p.produce_name, p.category;
GO
