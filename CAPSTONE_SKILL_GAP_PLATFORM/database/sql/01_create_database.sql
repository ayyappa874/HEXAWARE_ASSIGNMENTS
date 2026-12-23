/* ============================================================================
   Script: 01_create_database.sql
   Purpose: Create the primary SkillGapDB relational database on SQL Server.
   Execution Order: 1 of 10
   ============================================================================ */

IF DB_ID(N'SkillGapDB') IS NULL
BEGIN
    CREATE DATABASE SkillGapDB;
    PRINT 'Database SkillGapDB created successfully.';
END
ELSE
BEGIN
    PRINT 'Database SkillGapDB already exists.';
END
GO

USE SkillGapDB;
GO
