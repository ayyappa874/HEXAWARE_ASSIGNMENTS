# Day 16 – Set 1: Payment File Ingestion

**Python 3.9+ | Standard library only**

A payment operations pipeline reads settlement rows, validates amounts and payment modes, reconciles settled values, and reports rejected records without stopping the whole job.

## Concepts covered
- Custom exception hierarchy and exception chaining with `raise ... from ...`
- `try / except / else / finally`
- Class-based and `contextlib` context managers
- `Decimal` for monetary values
- `Counter`, `defaultdict` and comprehensions
- Audit logging and rejected-row reporting

## Files
- `payment_ingest.py` – ingestion, validation, reconciliation and summary report.
- `gen_input.py` – creates the repeatable 200-row sample input.
- Generated files: `payments_input.csv`, `valid_payments.csv`, `rejected_rows.csv`, `audit.log`, `error_summary.txt`.
- `execution_check.txt` – local run results.
- `Screenshots/` – add your own terminal screenshots.

## Run
```bash
python gen_input.py
python payment_ingest.py
```
