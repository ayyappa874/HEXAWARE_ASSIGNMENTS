# Day 09 – SQL Server & MongoDB Database Assignment

A structured portfolio repository containing the Day 09 database assignment completed for practice in SQL Server and MongoDB.

## Business scenarios

### 1. Retail Order Fulfilment
- Order summary and low-stock SQL views
- Order placement stored procedure with transaction handling
- Scalar function for order total including 18% tax
- Inline table-valued function for customer orders
- Cursor procedure for pending-order follow-ups
- MongoDB view for order-status counts

### 2. Insurance Premium Processing
- View for policies expiring within 30 days
- Policy renewal stored procedure with transaction handling and audit logging
- Scalar function for no-claim premium discount
- Cursor procedure to mark overdue policies as lapsed
- MongoDB view for unresolved customer complaints

## Repository structure

```text
DAY-09-SQL-MongoDB/
├── README.md
├── sql/
│   ├── set01_retail_order_fulfilment/
│   │   └── retail_order_fulfilment.sql
│   └── set02_insurance_premium_processing/
│       └── insurance_premium_processing.sql
├── mongodb/
│   ├── set01_retail_order_fulfilment/
│   │   └── order_status_counts.js
│   └── set02_insurance_premium_processing/
│       └── unresolved_customer_complaints.js
└── .gitignore
```

## Technologies
- Microsoft SQL Server / T-SQL
- MongoDB / MongoDB Shell JavaScript

## How to run

### SQL Server
1. Open SQL Server Management Studio (SSMS) or Azure Data Studio.
2. Connect to your SQL Server instance.
3. Select the database containing the required tables.
4. Open the relevant `.sql` file.
5. Execute the script in sections, in order.

### MongoDB
1. Connect to the database containing the source collection.
2. Open `mongosh`.
3. Select the correct database using `use your_database_name`.
4. Run the relevant `.js` file or paste its commands into the shell.

## Required database objects

These scripts define views, procedures and functions; they do not create the underlying business tables.

**Retail scenario** expects tables/collections such as:
- SQL tables: `Orders`, `OrderItems`, `Products`, `FollowUp`
- MongoDB collection: `orders`

**Insurance scenario** expects SQL tables:
- `Policy`, `Customer`, `Claims`, `PolicyAudit`
- MongoDB collection: `customer_communications`

The exact column names and data types must match the assignment database schema.

## Important implementation notes

- The `PlaceOrder` procedure and `fn_OrderTotalWithTax` function rely on `OrderItems.UnitPrice`. Confirm that this column exists and is populated in your database. The supplied `PlaceOrder` procedure inserts `OrderID`, `ProductID`, and `Quantity` only.
- `UpdatePendingOrders` uses a cursor, as provided in the assignment. The question heading mentions a set-based alternative, but no set-based query was included in the supplied document.
- The scripts use SQL Server syntax (`GO`, `THROW`, `SCOPE_IDENTITY`, `GETDATE`) and are not intended for MySQL.
- Run against a test database first. The procedures update stock, policy status, premium values and audit/follow-up tables.

## Suggested GitHub repository description

`Day 09 database assignment demonstrating SQL Server views, stored procedures, transactions, functions, cursors, and MongoDB aggregation views across retail and insurance use cases.`

## Suggested topics

`sql-server` `t-sql` `mongodb` `database` `stored-procedures` `sql-views` `transactions` `database-programming`
