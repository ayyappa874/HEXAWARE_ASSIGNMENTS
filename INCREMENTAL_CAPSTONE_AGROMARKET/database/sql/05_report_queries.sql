/* ============================================================================
   Script: 05_report_queries.sql
   Purpose: Standalone SQL queries demonstrating R1-R3 reporting.
   Execution Order: 5 of 8
   ============================================================================ */

USE AgroMarketDB;
GO

-- R1: Farmer Revenue & Sales Performance
SELECT * FROM dbo.vw_FarmerSalesPerformance ORDER BY total_revenue DESC;

-- R2: Batch Inventory & Expiry Risk
SELECT * FROM dbo.vw_BatchInventoryStatus ORDER BY risk_level, days_to_expiry;

-- R3: Top Produce Demand Ranking
SELECT * FROM dbo.vw_TopProduceDemand ORDER BY demand_rank;
GO
