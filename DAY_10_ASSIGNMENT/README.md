# Day 10 – Set 1: Retail Price Change Audit

## Business scenario
A retailer needs a tamper-evident history of price changes and must prevent products from being sold below cost.

## Files
- `SQL/triggers.sql` – creates the product price, audit and rejection-log tables, then defines the AFTER UPDATE and INSTEAD OF UPDATE triggers.
- `SQL/test_evidence.sql` – tests single-row and multi-row updates, below-cost rejection, mixed updates, no-op updates and audit permissions.
- `MongoDB/watch_changes.js` – watches price changes in `retail.products` using a MongoDB change stream.
- `Screenshots/` – add your own screenshots of actual execution results here.

## Concepts demonstrated
- SQL Server `inserted` and `deleted` pseudo-tables
- Set-based, multi-row-safe triggers
- AFTER and INSTEAD OF triggers
- Audit logging and rejected-attempt logging
- MongoDB change streams and pre/post images

## Run order
1. Select a dedicated SQL Server practice database.
2. Run `SQL/triggers.sql`.
3. Run `SQL/test_evidence.sql`.
4. Configure MongoDB as a replica set and run `MongoDB/watch_changes.js` using `mongosh`.

## Important notes
- The SQL setup drops and recreates its demo tables. Do not run it in a database containing data you need.
- MongoDB change streams require a replica set or sharded cluster.
- The change stream observes committed changes; it cannot reject a below-cost price. Use SQL triggers, MongoDB schema validation or application logic for enforcement.
- Add screenshots only after you have run the scripts yourself.
