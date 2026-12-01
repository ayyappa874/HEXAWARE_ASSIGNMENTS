# Day 12 – Set 1: Insurance Policy Hierarchy

**Python 3.10+ | Standard library only**

An insurer sells motor, health and travel policies with individual premium formulas and a common reporting interface.

## Files
- `policy.py` – `PolicyStatus` enum, abstract `Policy`, Motor/Health/Travel policy classes and status/property validation.
- `reporting.py` – one polymorphic report loop.
- `collection.py` – 2D monthly collection list with row/column totals.
- `home_policy.py` – HomePolicy subclass added as a separate module.
- `main.py` – demonstrations for all tasks.
- `test_policies.py` – premium checks against hand-calculated values.
- `Screenshots/` – add screenshots of your execution.

## Run
```powershell
python --version
python main.py
python test_policies.py
```

The rates and premium formulas are the assignment's stated choices; see the source document for the complete formulas and class diagram.
