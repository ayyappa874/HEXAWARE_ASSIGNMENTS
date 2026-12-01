/* DAY 10 - SET 1 TEST EVIDENCE
   Run after Set01 triggers.sql in the same practice database.
   Run once against a freshly created schema.
*/
SET NOCOUNT ON;

INSERT dbo.product_price (product_id, product_name, cost_price, price) VALUES
(1, N'Pen', 5.00, 10.00),
(2, N'Notebook', 20.00, 35.00),
(3, N'Bag', 300.00, 500.00),
(4, N'Bottle', 50.00, 90.00);

SELECT * FROM dbo.product_price ORDER BY product_id;

-- Test 1: single-row valid update; expect 10.00 -> 12.00.
UPDATE dbo.product_price SET price = 12.00 WHERE product_id = 1;
SELECT * FROM dbo.price_audit;

-- Test 2: multi-row valid update; expect two audit rows.
UPDATE dbo.product_price SET price = price * 1.10 WHERE product_id IN (2, 3);
SELECT * FROM dbo.price_audit ORDER BY audit_id;

-- Test 3: below-cost update; Notebook remains 38.50 and attempt is logged.
UPDATE dbo.product_price SET price = 15.00 WHERE product_id = 2;
SELECT product_id, price FROM dbo.product_price WHERE product_id = 2;
SELECT * FROM dbo.price_reject_log;
SELECT COUNT(*) AS audit_rows FROM dbo.price_audit;

-- Test 4: mixed update; Bag succeeds, Bottle is rejected.
UPDATE dbo.product_price SET price = price - 60 WHERE product_id IN (3, 4);
SELECT * FROM dbo.product_price ORDER BY product_id;
SELECT * FROM dbo.price_audit ORDER BY audit_id;
SELECT * FROM dbo.price_reject_log ORDER BY reject_id;

-- Test 5: no-op update; audit count should remain four.
UPDATE dbo.product_price SET price = price WHERE product_id = 1;
SELECT COUNT(*) AS audit_rows FROM dbo.price_audit;

-- Test 6: permission test must be run as a non-owner login.
-- UPDATE dbo.price_audit SET new_price = 1 WHERE audit_id = 1;
