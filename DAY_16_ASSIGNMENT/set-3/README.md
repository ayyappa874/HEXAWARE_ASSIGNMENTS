# Day 16 – Set 3: Sales Analytics and SQL Reconciliation

**Python 3.9+ | Standard library only**

A retail analyst compares Python sales analytics with equivalent SQL reports using a repeatable sample dataset.

## Concepts covered
- Dictionary comprehensions and generator expressions
- `Counter` and `statistics`
- `itertools.tee`, `filterfalse` and `groupby`
- `Decimal` for accurate monetary calculations
- Custom `DataQualityError` and generator-based CSV loading
- Python-to-SQL reconciliation, including tie-breaking, NULL handling and rounding

## Files
- `sales_analytics.py` – analytics functions and SQL comparison using SQLite.
- `gen_sales.py` – creates the repeatable sample sales CSV.
- `sales_data.csv` – generated input data.
- `sales_reconciliation.sql` – include/run the SQL Server script separately if supplied in the assignment source.
- `execution_check.txt` – local run results.
- `Screenshots/` – add your own terminal screenshots.

## Run
```bash
python gen_sales.py
python sales_analytics.py
```

**SQL note:** The assignment states that SQL Server was unavailable during its original test. The Python program uses SQLite for its local comparison; the T-SQL statements should be run separately in SQL Server for SQL Server verification.
