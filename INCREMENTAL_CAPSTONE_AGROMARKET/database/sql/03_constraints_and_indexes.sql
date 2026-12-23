/* ============================================================================
   Script: 03_constraints_and_indexes.sql
   Purpose: Enforce CHECK constraints and performance indexes.
   Execution Order: 3 of 8
   ============================================================================ */

USE AgroMarketDB;
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_Produce_FarmerId')
    CREATE INDEX IX_Produce_FarmerId ON dbo.Produce(farmer_id);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_HarvestBatch_ProduceId')
    CREATE INDEX IX_HarvestBatch_ProduceId ON dbo.HarvestBatch(produce_id);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_Inventory_BatchId')
    CREATE INDEX IX_Inventory_BatchId ON dbo.Inventory(batch_id);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_Orders_BuyerId')
    CREATE INDEX IX_Orders_BuyerId ON dbo.Orders(buyer_id);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_OrderItem_OrderId')
    CREATE INDEX IX_OrderItem_OrderId ON dbo.OrderItem(order_id);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_Traceability_BatchId_Time')
    CREATE INDEX IX_Traceability_BatchId_Time ON dbo.Traceability(batch_id, event_timestamp);
GO
