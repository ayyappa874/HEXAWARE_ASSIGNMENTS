# Day 15 – Set 3: Invoice Due-Date and Time-Zone Calculator

**Python 3.9+**

A global billing team calculates invoice due dates and overdue days for customers in different time zones.

## Concepts covered
- `datetime` and `timedelta`
- `zoneinfo` and `astimezone()`
- Naive versus timezone-aware datetimes
- `Optional` return types and guard clauses
- Working-day calculation with weekends and holidays
- `sorted()` with a lambda key

## Files
- `main.py` – invoice calculations, timezone conversions and test cases.
- `README.md` – project overview and run instructions.
- `execution_check.txt` – output from the local execution check.
- `Screenshots/` – add your own terminal screenshots.

## Run
```bash
python --version
python main.py
```

The assignment fixes the reference time at 30 November 2026, 12:00 UTC, to make its output repeatable.
