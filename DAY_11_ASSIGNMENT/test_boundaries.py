"""Boundary and rule checks for the billing engine (Day 11, Set 2).
 
Run:  python test_boundaries.py
Expected values were worked out by hand from the tariff:
    slab 1: 3.00 x first 100 units        = 300.00
    slab 2: 4.50 x next 100 units (101-200) = 450.00
    slab 3: 6.50 x next 200 units (201-400) = 1,300.00
    slab 4: 8.00 x every unit above 400
Domestic fixed charge is Rs 50.00.
"""
from main import Bill, calculate_bill
 
# (units, expected slab, expected energy charge, expected domestic bill with no surcharge/rebate)
BOUNDARIES: list[tuple[float, str, float, float]] = [
    (0,   "Slab 1 (0-100)",     0.00,    50.00),
    (100, "Slab 1 (0-100)",     300.00,  350.00),
    (101, "Slab 2 (101-200)",   304.50,  354.50),
    (200, "Slab 2 (101-200)",   750.00,  800.00),
    (201, "Slab 3 (201-400)",   756.50,  806.50),
    (400, "Slab 3 (201-400)",   2050.00, 2100.00),
    (401, "Slab 4 (above 400)", 2058.00, 2108.00),
]
 
# (description, units, paid online, days late, expected total) - 250 units, domestic:
# energy 1,075.00 + fixed 50.00 = subtotal 1,125.00
PAYMENT_RULES: list[tuple[str, float, bool, int, float]] = [
    ("Offline, on time",      250, False, 0, 1125.00),
    ("Online, on time (-1%)", 250, True,  0, 1113.75),
    ("Offline, late (+2%)",   250, False, 7, 1147.50),
    ("Online, late (+2%, no rebate)", 250, True, 7, 1147.50),
]
 
 
def main() -> None:
    passed: int = 0
    total_tests: int = len(BOUNDARIES) + len(PAYMENT_RULES)
 
    print(f"=== Slab boundary tests (domestic, Rs 50 fixed, offline, on time) ===")
    print(f"{'Units':>5}  {'Slab reached':<19}{'Energy':>9}{'Expected':>10}"
          f"{'Bill':>10}{'Expected':>10}  OK")
    for units, slab, energy, bill_total in BOUNDARIES:
        bill: Bill = calculate_bill(units, "domestic", 50.0, False, 0)
        ok: bool = (bill.slab == slab and bill.energy == energy and bill.total == bill_total)
        passed += 1 if ok else 0
        print(f"{units:>5}  {bill.slab:<19}{bill.energy:>9,.2f}{energy:>10,.2f}"
              f"{bill.total:>10,.2f}{bill_total:>10,.2f}  {'OK' if ok else 'NO'}")
 
    print(f"")
    print(f"=== Surcharge and rebate tests (250 units, domestic) ===")
    print(f"{'Case':<32}{'Late':>8}{'Rebate':>8}{'Total':>10}{'Expected':>10}  OK")
    for label, units, online, late, expected in PAYMENT_RULES:
        bill = calculate_bill(units, "domestic", 50.0, online, late)
        ok = bill.total == expected
        passed += 1 if ok else 0
        print(f"{label:<32}{bill.late_fee:>8,.2f}{bill.rebate:>8,.2f}{bill.total:>10,.2f}"
              f"{expected:>10,.2f}  {'OK' if ok else 'NO'}")
 
    print(f"")
    print(f"Result: {passed} of {total_tests} checks passed.")
 
 
if __name__ == "__main__":
    main()
