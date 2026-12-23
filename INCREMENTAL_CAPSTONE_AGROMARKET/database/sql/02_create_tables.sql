/* ============================================================================
   Script: 02_create_tables.sql
   Purpose: Idempotently create all 11 normalized tables (10 core + AppUser).
   Execution Order: 2 of 8
   ============================================================================ */

USE AgroMarketDB;
GO

IF OBJECT_ID(N'dbo.Farmer', N'U') IS NULL
CREATE TABLE dbo.Farmer (
    farmer_id   INT IDENTITY(1,1) PRIMARY KEY,
    farmer_name NVARCHAR(100) NOT NULL,
    phone       VARCHAR(15)   NOT NULL UNIQUE,
    email       NVARCHAR(255) NULL,
    address     NVARCHAR(300) NULL,
    created_at  DATETIME2     NULL DEFAULT SYSDATETIME()
);
GO

IF OBJECT_ID(N'dbo.Buyer', N'U') IS NULL
CREATE TABLE dbo.Buyer (
    buyer_id   INT IDENTITY(1,1) PRIMARY KEY,
    buyer_name NVARCHAR(100) NOT NULL,
    phone      VARCHAR(15)   NOT NULL UNIQUE,
    email      NVARCHAR(255) NULL,
    address    NVARCHAR(300) NULL,
    created_at DATETIME2     NULL DEFAULT SYSDATETIME()
);
GO

IF OBJECT_ID(N'dbo.Produce', N'U') IS NULL
CREATE TABLE dbo.Produce (
    produce_id   INT IDENTITY(1,1) PRIMARY KEY,
    farmer_id    INT           NOT NULL,
    produce_name NVARCHAR(100) NOT NULL,
    category     NVARCHAR(50)  NULL,
    unit         NVARCHAR(20)  NOT NULL,
    description  NVARCHAR(300) NULL,
    created_at   DATETIME2     NULL DEFAULT SYSDATETIME(),
    CONSTRAINT FK_Produce_Farmer FOREIGN KEY (farmer_id) REFERENCES dbo.Farmer(farmer_id)
);
GO

IF OBJECT_ID(N'dbo.HarvestBatch', N'U') IS NULL
CREATE TABLE dbo.HarvestBatch (
    batch_id             INT IDENTITY(1,1) PRIMARY KEY,
    produce_id           INT           NOT NULL,
    harvest_date         DATE          NOT NULL,
    quantity             DECIMAL(10,2) NOT NULL,
    storage_temperature  DECIMAL(5,2)  NULL,
    expected_expiry_date DATE          NULL,
    batch_status         NVARCHAR(30)  NULL DEFAULT N'Available',
    humidity             DECIMAL(5,2)  NULL,
    initial_quality      DECIMAL(4,2)  NULL,
    CONSTRAINT FK_HarvestBatch_Produce FOREIGN KEY (produce_id) REFERENCES dbo.Produce(produce_id)
);
GO

IF OBJECT_ID(N'dbo.Inventory', N'U') IS NULL
CREATE TABLE dbo.Inventory (
    inventory_id       INT IDENTITY(1,1) PRIMARY KEY,
    batch_id           INT           NOT NULL,
    available_quantity DECIMAL(10,2) NOT NULL,
    reserved_quantity  DECIMAL(10,2) NULL DEFAULT 0,
    last_updated       DATETIME2     NULL DEFAULT SYSDATETIME(),
    CONSTRAINT FK_Inventory_HarvestBatch FOREIGN KEY (batch_id) REFERENCES dbo.HarvestBatch(batch_id)
);
GO

IF OBJECT_ID(N'dbo.Orders', N'U') IS NULL
CREATE TABLE dbo.Orders (
    order_id     INT IDENTITY(1,1) PRIMARY KEY,
    buyer_id     INT           NOT NULL,
    order_date   DATETIME2     NULL DEFAULT SYSDATETIME(),
    total_amount DECIMAL(12,2) NULL DEFAULT 0,
    order_status NVARCHAR(30)  NULL DEFAULT N'Pending',
    CONSTRAINT FK_Orders_Buyer FOREIGN KEY (buyer_id) REFERENCES dbo.Buyer(buyer_id)
);
GO

IF OBJECT_ID(N'dbo.OrderItem', N'U') IS NULL
CREATE TABLE dbo.OrderItem (
    item_id    INT IDENTITY(1,1) PRIMARY KEY,
    order_id   INT           NOT NULL,
    batch_id   INT           NOT NULL,
    quantity   DECIMAL(10,2) NOT NULL,
    unit_price DECIMAL(10,2) NOT NULL,
    subtotal   AS (quantity * unit_price),
    CONSTRAINT FK_OrderItem_Orders FOREIGN KEY (order_id) REFERENCES dbo.Orders(order_id),
    CONSTRAINT FK_OrderItem_HarvestBatch FOREIGN KEY (batch_id) REFERENCES dbo.HarvestBatch(batch_id)
);
GO

IF OBJECT_ID(N'dbo.Delivery', N'U') IS NULL
CREATE TABLE dbo.Delivery (
    delivery_id      INT IDENTITY(1,1) PRIMARY KEY,
    order_id         INT           NOT NULL,
    delivery_address NVARCHAR(300) NOT NULL,
    delivery_status  NVARCHAR(30)  NULL DEFAULT N'Pending',
    dispatch_date    DATETIME2     NULL,
    delivered_date   DATETIME2     NULL,
    transport_cost   DECIMAL(10,2) NULL,
    CONSTRAINT FK_Delivery_Orders FOREIGN KEY (order_id) REFERENCES dbo.Orders(order_id)
);
GO

IF OBJECT_ID(N'dbo.Traceability', N'U') IS NULL
CREATE TABLE dbo.Traceability (
    trace_id          INT IDENTITY(1,1) PRIMARY KEY,
    batch_id          INT           NOT NULL,
    event_type        NVARCHAR(100) NOT NULL,
    event_description NVARCHAR(300) NULL,
    event_timestamp   DATETIME2     NULL DEFAULT SYSDATETIME(),
    location          NVARCHAR(200) NULL,
    CONSTRAINT FK_Traceability_HarvestBatch FOREIGN KEY (batch_id) REFERENCES dbo.HarvestBatch(batch_id)
);
GO

IF OBJECT_ID(N'dbo.PriceRecommendation', N'U') IS NULL
CREATE TABLE dbo.PriceRecommendation (
    recommendation_id     INT IDENTITY(1,1) PRIMARY KEY,
    produce_id            INT           NOT NULL,
    recommended_price     DECIMAL(10,2) NOT NULL,
    prediction_date       DATETIME2     NULL DEFAULT SYSDATETIME(),
    model_version         NVARCHAR(50)  NULL,
    recommendation_reason NVARCHAR(300) NULL,
    CONSTRAINT FK_PriceRecommendation_Produce FOREIGN KEY (produce_id) REFERENCES dbo.Produce(produce_id)
);
GO

IF OBJECT_ID(N'dbo.AppUser', N'U') IS NULL
CREATE TABLE dbo.AppUser (
    user_id          INT IDENTITY(1,1) PRIMARY KEY,
    user_code        NVARCHAR(30)  NOT NULL UNIQUE,
    full_name        NVARCHAR(100) NOT NULL,
    email            NVARCHAR(255) NOT NULL UNIQUE,
    password_hash    NVARCHAR(255) NOT NULL,
    user_role        NVARCHAR(20)  NOT NULL,
    account_status   NVARCHAR(20)  NOT NULL DEFAULT N'ACTIVE',
    linked_farmer_id INT           NULL,
    linked_buyer_id  INT           NULL,
    created_at       DATETIME2     NOT NULL DEFAULT SYSDATETIME(),
    CONSTRAINT FK_AppUser_Farmer FOREIGN KEY (linked_farmer_id) REFERENCES dbo.Farmer(farmer_id),
    CONSTRAINT FK_AppUser_Buyer FOREIGN KEY (linked_buyer_id) REFERENCES dbo.Buyer(buyer_id),
    CONSTRAINT CK_AppUser_Role CHECK (user_role IN (N'FARMER', N'BUYER', N'MARKET_ADMIN')),
    CONSTRAINT CK_AppUser_Status CHECK (account_status IN (N'ACTIVE', N'PENDING', N'REJECTED'))
);
GO
