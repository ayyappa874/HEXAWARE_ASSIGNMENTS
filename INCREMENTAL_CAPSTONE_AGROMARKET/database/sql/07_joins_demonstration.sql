/* ============================================================================
   Script: 07_joins_demonstration.sql
   Purpose: Demonstrate INNER, LEFT, and multi-table JOIN queries.
   Execution Order: 7 of 8
   ============================================================================ */

USE AgroMarketDB;
GO

-- Full farm-to-fork order lineage JOIN
SELECT
    o.order_id,
    b.buyer_name,
    f.farmer_name,
    p.produce_name,
    hb.batch_id,
    oi.quantity,
    oi.unit_price,
    oi.subtotal,
    d.delivery_status
FROM dbo.Orders o
INNER JOIN dbo.Buyer b ON o.buyer_id = b.buyer_id
INNER JOIN dbo.OrderItem oi ON o.order_id = oi.order_id
INNER JOIN dbo.HarvestBatch hb ON oi.batch_id = hb.batch_id
INNER JOIN dbo.Produce p ON hb.produce_id = p.produce_id
INNER JOIN dbo.Farmer f ON p.farmer_id = f.farmer_id
LEFT JOIN dbo.Delivery d ON o.order_id = d.order_id
ORDER BY o.order_id, oi.item_id;
GO
