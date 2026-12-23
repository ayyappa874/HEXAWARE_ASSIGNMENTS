/* ============================================================================
   Script: 01_create_database.sql
   Purpose: Create the AgroMarketDB database if it does not already exist.
   Execution Order: 1 of 8
   ============================================================================ */

IF DB_ID(N'AgroMarketDB') IS NULL
BEGIN
    CREATE DATABASE AgroMarketDB;
END
GO

USE AgroMarketDB;
GO
