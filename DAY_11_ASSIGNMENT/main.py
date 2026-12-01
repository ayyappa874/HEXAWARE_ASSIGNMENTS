"""Utility Billing Calculator - Day 11, Set 2 (Python 3.10+).
 
Run:  python main.py
"""
import math
import sys
from dataclasses import dataclass
 
# ---------------------------------------------------------------- tariff constants
SLAB1_LIMIT: int = 100            # units 0-100
SLAB2_LIMIT: int = 200            # units 101-200
SLAB3_LIMIT: int = 400            # units 201-400, above 400 is slab 4
RATE_1: float = 3.00              # Rs per unit
RATE_2: float = 4.50
RATE_3: float = 6.50
RATE_4: float = 8.00
 
LATE_RATE: float = 0.02           # 2% surcharge when the bill is paid after the due date
REBATE_RATE: float = 0.01         # 1% rebate for paying online on time
MAX_READING: float = 100_000      # above this a reading is treated as a meter error
WIDTH: int = 46                   # width of the printed bill
 
MONTHS: list[str] = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                     "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONTHLY_UNITS: list[float] = [95, 100, 140, 200, 260, 410, 520, 480, 330, 201, 120, 101]
 
 
@dataclass
class Bill:
    category: str
    units: float
    slab: str
    rate: float
    energy: float
    fixed: float
    subtotal: float
    late_fee: float
    rebate: float
    total: float
 
 
# ---------------------------------------------------------------- Task 1: slabs (if-elif)
def energy_charge(units: float) -> tuple[float, str, float]:
    """Return (energy charge, slab reached, rate of that slab) for the units consumed."""
    charge: float
    label: str
    rate: float
    if units <= SLAB1_LIMIT:
        charge = units * RATE_1
        label, rate = "Slab 1 (0-100)", RATE_1
    elif units <= SLAB2_LIMIT:
        charge = SLAB1_LIMIT * RATE_1 + (units - SLAB1_LIMIT) * RATE_2
        label, rate = "Slab 2 (101-200)", RATE_2
    elif units <= SLAB3_LIMIT:
        charge = (SLAB1_LIMIT * RATE_1
                  + (SLAB2_LIMIT - SLAB1_LIMIT) * RATE_2
                  + (units - SLAB2_LIMIT) * RATE_3)
        label, rate = "Slab 3 (201-400)", RATE_3
    else:
        charge = (SLAB1_LIMIT * RATE_1
                  + (SLAB2_LIMIT - SLAB1_LIMIT) * RATE_2
                  + (SLAB3_LIMIT - SLAB2_LIMIT) * RATE_3
                  + (units - SLAB3_LIMIT) * RATE_4)
        label, rate = "Slab 4 (above 400)", RATE_4
    return round(charge, 2), label, rate
 
 
# ---------------------------------------------------------------- Task 2: category (match/case)
def category_details(text: str) -> tuple[str, float] | None:
    """Map what the user typed to (category name, fixed monthly charge); None if unknown."""
    match text.strip().lower():
        case "domestic" | "d":
            return "domestic", 50.0
        case "commercial" | "c":
            return "commercial", 150.0
        case "industrial" | "i":
            return "industrial", 400.0
        case _:
            return None
 
 
# ---------------------------------------------------------------- Task 3: surcharge and rebate
def calculate_bill(units: float, category: str, fixed_charge: float,
                   paid_online: bool, days_late: int) -> Bill:
    energy, slab, rate = energy_charge(units)
    subtotal: float = energy + fixed_charge
 
    # Surcharge: the comparison days_late > 0 is evaluated first, then the conditional expression.
    late_fee: float = round(subtotal * LATE_RATE, 2) if days_late > 0 else 0.0
 
    # PRECEDENCE (deliberate, written without brackets): comparison (>) binds tighter than
    # not, not binds tighter than and.  So
    #     paid_online and not days_late > 0
    # is read as
    #     paid_online and (not (days_late > 0))
    # i.e. the rebate is for customers who pay online AND are not late.  Without knowing the
    # order it is easy to misread it as (paid_online and not days_late) > 0.
    rebate_applies: bool = paid_online and not days_late > 0
    rebate: float = round(subtotal * REBATE_RATE, 2) if rebate_applies else 0.0
 
    # + and - have equal precedence and run left to right on the amounts worked out above.
    total: float = round(subtotal + late_fee - rebate, 2)
    return Bill(category, units, slab, rate, energy, fixed_charge,
                subtotal, late_fee, rebate, total)
 
 
# ---------------------------------------------------------------- Task 5: output and validation
def row(label: str, value: str) -> str:
    return f"{label:<26}{value:>{WIDTH - 26}}"
 
 
def print_bill(bill: Bill, number: int) -> None:
    title: str = f"ELECTRICITY BILL #{number} - {bill.category.upper()}"
    late_text: str = f"{bill.late_fee:+,.2f}" if bill.late_fee > 0 else f"{0.0:,.2f}"
    rebate_text: str = f"{-bill.rebate:+,.2f}" if bill.rebate > 0 else f"{0.0:,.2f}"
    print(f"{'=' * WIDTH}")
    print(f"{title:^{WIDTH}}")
    print(f"{'=' * WIDTH}")
    print(row("Units consumed", f"{bill.units:,.1f} kWh"))
    print(row("Highest slab reached", bill.slab))
    print(row("Rate in that slab (Rs)", f"{bill.rate:.2f}"))
    print(row("Energy charge (Rs)", f"{bill.energy:,.2f}"))
    print(row("Fixed charge (Rs)", f"{bill.fixed:,.2f}"))
    print(row("Subtotal (Rs)", f"{bill.subtotal:,.2f}"))
    print(row("Late surcharge (Rs)", late_text))
    print(row("Online rebate (Rs)", rebate_text))
    print(f"{'-' * WIDTH}")
    print(row("TOTAL PAYABLE (Rs)", f"{bill.total:,.2f}"))
    print(f"{'=' * WIDTH}")
 
 
def parse_reading(text: str) -> tuple[float | None, str]:
    """Return (units, "") for a good reading or (None, reason) for a bad one."""
    if text == "":
        return None, "empty input"
    try:
        value: float = float(text)
    except ValueError:
        return None, f"'{text}' is not a number"
    if not math.isfinite(value):
        return None, "reading must be a finite number"
    if value < 0:
        return None, "reading cannot be negative"
    if value > MAX_READING:
        return None, f"reading above {MAX_READING:,.0f} units looks like a meter error"
    return value, ""
 
 
def read_line(prompt: str) -> str:
    answer: str = input(prompt)
    if not sys.stdin.isatty():
        print(f"{answer}")        # echo piped input so recorded sample runs read like a session
    return answer
 
 
def ask_category() -> tuple[str, float]:
    while True:
        details = category_details(read_line("Consumer category - (d)omestic, (c)ommercial, "
                                             "(i)ndustrial: "))
        if details is not None:
            return details
        print(f"  Invalid category. Type domestic, commercial or industrial (or d / c / i).")
 
 
def ask_yes_no(prompt: str) -> bool:
    while True:
        answer: str = read_line(prompt).strip().lower()
        if answer in ("y", "yes"):
            return True
        if answer in ("n", "no"):
            return False
        print(f"  Please answer y or n.")
 
 
def ask_days_late() -> int:
    while True:
        text: str = read_line("Days after the due date the bill is paid (0 = on time): ").strip()
        try:
            days: int = int(text)
        except ValueError:
            print(f"  '{text}' is not a whole number of days.")
            continue
        if days < 0:
            print(f"  Days late cannot be negative.")
            continue
        return days
 
 
# ---------------------------------------------------------------- Task 4: for loop (12 months)
def print_statement(category: str, fixed: float, paid_online: bool, days_late: int) -> None:
    year_total: float = 0.0
    year_units: float = 0.0
    peak_month: str = ""
    peak_units: float = -1.0
    print(f"")
    print(f"12-month consumption statement - {category}")
    print(f"{'Month':<5}{'Units':>8}{'Energy':>12}{'Fixed':>9}"
          f"{'Late':>9}{'Rebate':>9}{'Total':>12}")
    print(f"{'-' * 64}")
    for month, units in zip(MONTHS, MONTHLY_UNITS):
        bill: Bill = calculate_bill(units, category, fixed, paid_online, days_late)
        year_total += bill.total
        year_units += units
        if units > peak_units:
            peak_units, peak_month = units, month
        print(f"{month:<5}{units:>8,.1f}{bill.energy:>12,.2f}{bill.fixed:>9,.2f}"
              f"{bill.late_fee:>9,.2f}{bill.rebate:>9,.2f}{bill.total:>12,.2f}")
    print(f"{'-' * 64}")
    print(f"{'Year':<5}{year_units:>8,.1f}{'':>39}{year_total:>12,.2f}")
    print(f"Peak month: {peak_month} ({peak_units:,.1f} units); "
          f"average monthly bill: Rs {year_total / len(MONTHS):,.2f}")
    print(f"")
 
 
# ---------------------------------------------------------------- Task 4: while loop (until 'q')
def readings_session(category: str, fixed: float, paid_online: bool, days_late: int) -> None:
    issued: int = 0
    invalid: int = 0
    billed: float = 0.0
    print(f"Enter meter readings (units consumed), one per line. Type q to finish.")
    while True:
        try:
            text: str = read_line("Reading (units) or q: ").strip().lower()
        except EOFError:
            print(f"End of input - treated as q.")
            break
        if text == "q":
            break
        units, error = parse_reading(text)
        if units is None:
            invalid += 1
            print(f"  Invalid reading: {error}. Please try again.")
            continue
        issued += 1
        bill: Bill = calculate_bill(units, category, fixed, paid_online, days_late)
        billed += bill.total
        print_bill(bill, issued)
    print(f"Session summary: {issued} bill(s) issued, {invalid} invalid reading(s), "
          f"total billed Rs {billed:,.2f}")
 
 
def main() -> None:
    print(f"=== Utility Billing Calculator ===")
    try:
        category, fixed = ask_category()
        paid_online: bool = ask_yes_no("Pay online? (y/n): ")
        days_late: int = ask_days_late()
        if ask_yes_no("Print the 12-month statement? (y/n): "):
            print_statement(category, fixed, paid_online, days_late)
        readings_session(category, fixed, paid_online, days_late)
    except EOFError:
        print(f"Input ended - program stopped.")
 
 
if __name__ == "__main__":
    main()
