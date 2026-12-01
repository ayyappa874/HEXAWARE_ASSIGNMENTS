"""Day 15 - Set 3 : Invoice Due-Date and Time-Zone Calculator"""
from __future__ import annotations
 
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Iterable, Optional
from zoneinfo import ZoneInfo
 
UTC = ZoneInfo("UTC")
KOLKATA = ZoneInfo("Asia/Kolkata")
NEW_YORK = ZoneInfo("America/New_York")
TERMS_DAYS = 30
NOW = datetime(2026, 11, 30, 12, 0, tzinfo=UTC)          # fixed "current time" for repeatable output
 
 
@dataclass(frozen=True)
class Invoice:
    invoice_id: str
    customer: str
    tz: ZoneInfo
    issued: datetime            # timezone-aware, in the customer's zone
    amount: float
    paid: bool = False
 
 
# ---------- Task 1: due date and overdue days ----------
def due_date(invoice: Invoice) -> datetime:
    return invoice.issued + timedelta(days=TERMS_DAYS)          # wall-clock arithmetic in the same zone
 
 
def overdue_days(invoice: Invoice, now: datetime = NOW, *, in_zone: bool = True) -> int:
    """Whole calendar days past the due date; 0 if not yet overdue.
    Dates are compared in the customer's own zone (in_zone=True) or in UTC."""
    zone = invoice.tz if in_zone else UTC
    return max((now.astimezone(zone).date() - due_date(invoice).astimezone(zone).date()).days, 0)
 
 
# ---------- Task 3: next working day ----------
def next_working_day(start: date, holidays: Iterable[date] = ()) -> date:
    holiday_set = set(holidays)
    day = start + timedelta(days=1)                    # always strictly after `start`
    while day.weekday() >= 5 or day in holiday_set:     # 5 = Saturday, 6 = Sunday
        day += timedelta(days=1)
    return day
 
 
# ---------- Task 4: Optional return and guard clauses ----------
def find_invoice(invoice_id: str, invoices: list[Invoice]) -> Optional[Invoice]:
    for inv in invoices:
        if inv.invoice_id == invoice_id:
            return inv
    return None                                         # the "not found" case is explicit
 
 
def collection_status(invoice_id: str, invoices: list[Invoice], now: datetime = NOW) -> str:
    invoice = find_invoice(invoice_id, invoices)
    if invoice is None:                                 # guard 1
        return f"{invoice_id}: not found"
    if invoice.paid:                                    # guard 2
        return f"{invoice_id}: already paid"
    days = overdue_days(invoice, now)
    if days == 0:                                       # guard 3
        return f"{invoice_id}: not overdue (due {due_date(invoice):%d %b %Y})"
    return f"{invoice_id}: {days} days overdue, amount {invoice.amount:,.2f}"
 
 
# ---------- Task 5: sorted() with a lambda key ----------
def overdue_report(invoices: list[Invoice], now: datetime = NOW) -> list[Invoice]:
    overdue = [i for i in invoices if not i.paid and overdue_days(i, now) > 0]
    return sorted(overdue, key=lambda i: (overdue_days(i, now), i.amount), reverse=True)
 
 
def fmt(dt):
    return f"{dt:%Y-%m-%d %H:%M} {dt.tzname()} (UTC{dt:%z})"
 
 
INVOICES = [
    Invoice("INV-001", "Asha Traders",  KOLKATA,  datetime(2026, 9, 15, 10, 0, tzinfo=KOLKATA),  12000.0),
    Invoice("INV-002", "Acme Corp",     NEW_YORK, datetime(2026, 10, 10, 9, 0, tzinfo=NEW_YORK),  8000.0),
    Invoice("INV-003", "Globex Ltd",    UTC,      datetime(2026, 10, 20, 8, 0, tzinfo=UTC),      15000.0),
    Invoice("INV-004", "Initech",       NEW_YORK, datetime(2026, 11, 10, 9, 0, tzinfo=NEW_YORK),  5000.0),
    Invoice("INV-005", "Meena Stores",  KOLKATA,  datetime(2026, 10, 15, 11, 0, tzinfo=KOLKATA),  9000.0),
    Invoice("INV-006", "Umbrella Inc",  NEW_YORK, datetime(2026, 9, 15, 9, 0, tzinfo=NEW_YORK),  20000.0, paid=True),
    Invoice("INV-007", "Hooli",         UTC,      datetime(2026, 10, 20, 9, 0, tzinfo=UTC),       7000.0),
    Invoice("INV-008", "Divya Exports", KOLKATA,  datetime(2026, 10, 31, 22, 0, tzinfo=KOLKATA),  6500.0),
]
 
 
def heading(t):
    print(f"\n=== {t} ===")
 
 
def run_cases():
    cases = []
 
    def case(label):
        def deco(f):
            cases.append((label, f))
            return f
        return deco
 
    @case("1. Due date crossing the New York DST end: wall-clock +30 days, but 721 real hours")
    def _():
        inv = INVOICES[1]
        due = due_date(inv)
        hours = (due.astimezone(UTC) - inv.issued.astimezone(UTC)).total_seconds() / 3600
        assert due.hour == 9 and due.utcoffset() == timedelta(hours=-5) and hours == 721
        return f"issued {fmt(inv.issued)} -> due {fmt(due)}; elapsed {hours:.0f} h (not 720)"
 
    @case("2. Same moment, different calendar date: Kolkata 00:30 is the previous day in UTC")
    def _():
        t = datetime(2026, 11, 1, 0, 30, tzinfo=KOLKATA)
        u = t.astimezone(UTC)
        assert t.date() != u.date() and t == u
        return f"{fmt(t)} == {fmt(u)}; dates {t.date()} vs {u.date()}"
 
    @case("3. Overdue day count depends on the zone used (due 23:00 in New York is already the next day in UTC)")
    def _():
        inv = Invoice("X", "Test", NEW_YORK, datetime(2026, 10, 31, 23, 0, tzinfo=NEW_YORK), 1.0)
        now = datetime(2026, 12, 1, 10, 0, tzinfo=UTC)         # 05:00 on 1 Dec in New York
        local, utc_based = overdue_days(inv, now), overdue_days(inv, now, in_zone=False)
        assert (local, utc_based) == (1, 0)
        return f"now = {fmt(now.astimezone(NEW_YORK))}: local zone -> {local} day(s), UTC dates -> {utc_based} day(s)"
 
    @case("4. Exactly on the due date is not overdue; one day later is 1 day overdue")
    def _():
        inv = INVOICES[2]
        on_due = datetime(2026, 11, 19, 12, 0, tzinfo=UTC)
        assert overdue_days(inv, on_due) == 0 and overdue_days(inv, on_due + timedelta(days=1)) == 1
        return f"due {due_date(inv):%d %b}: on due date -> 0, next day -> 1"
 
    @case("5. Month-end and leap year: +30 days from 30 Jan")
    def _():
        leap = Invoice("L", "t", UTC, datetime(2028, 1, 30, tzinfo=UTC), 1.0)
        normal = Invoice("N", "t", UTC, datetime(2027, 1, 30, tzinfo=UTC), 1.0)
        assert due_date(leap).date() == date(2028, 2, 29) and due_date(normal).date() == date(2027, 3, 1)
        return f"2028-01-30 -> {due_date(leap):%Y-%m-%d};  2027-01-30 -> {due_date(normal):%Y-%m-%d}"
 
    @case("6. Ambiguous local time when New York clocks go back (01:30 on 1 Nov 2026)")
    def _():
        first = datetime(2026, 11, 1, 1, 30, tzinfo=NEW_YORK, fold=0)
        second = datetime(2026, 11, 1, 1, 30, tzinfo=NEW_YORK, fold=1)
        assert first.utcoffset() != second.utcoffset() and first.astimezone(UTC) != second.astimezone(UTC)
        return f"fold=0 -> {first.astimezone(UTC):%H:%M} UTC ({first.tzname()}), fold=1 -> {second.astimezone(UTC):%H:%M} UTC ({second.tzname()})"
 
    @case("7. Non-existent local time when clocks go forward (02:30 on 8 Mar 2026)")
    def _():
        t = datetime(2026, 3, 8, 2, 30, tzinfo=NEW_YORK)
        back = t.astimezone(UTC).astimezone(NEW_YORK)
        assert (back.hour, back.minute) != (2, 30)
        return f"written {t:%H:%M}, after a round trip through UTC it becomes {back:%H:%M} {back.tzname()}"
 
    @case("8. Next working day: Friday -> Monday; holiday Monday -> Tuesday")
    def _():
        assert next_working_day(date(2026, 11, 27)) == date(2026, 11, 30)
        assert next_working_day(date(2026, 11, 27), [date(2026, 11, 30)]) == date(2026, 12, 1)
        return "Fri 27 Nov -> Mon 30 Nov; with 30 Nov a holiday -> Tue 1 Dec"
 
    @case("9. Next working day over a holiday chain and the year end")
    def _():
        hols = [date(2026, 12, 25), date(2026, 12, 28), date(2027, 1, 1)]
        assert next_working_day(date(2026, 12, 24), hols) == date(2026, 12, 29)
        assert next_working_day(date(2026, 12, 31), hols) == date(2027, 1, 4)
        return "Thu 24 Dec -> Tue 29 Dec (25 Dec holiday, weekend, 28 Dec holiday); Thu 31 Dec -> Mon 4 Jan 2027"
 
    @case("10. Naive and aware datetimes cannot be compared")
    def _():
        naive, aware = datetime(2026, 11, 30, 12, 0), NOW
        try:
            naive < aware
        except TypeError as e:
            return f"TypeError: {e}"
        raise AssertionError("expected TypeError")
 
    for label, f in cases:
        print(label)
        print("    ", f())
    print(f"{len(cases)} boundary cases passed")
 
 
if __name__ == "__main__":
    heading("Task 1: due date and overdue days (now = " + fmt(NOW) + ")")
    print(f"{'Invoice':<9}{'Zone':<17}{'Issued (local)':<18}{'Due (local)':<18}{'Overdue':>8}")
    for inv in INVOICES:
        status = "paid" if inv.paid else str(overdue_days(inv))
        print(f"{inv.invoice_id:<9}{inv.tz.key:<17}{inv.issued:%Y-%m-%d %H:%M}  {due_date(inv):%Y-%m-%d %H:%M}  {status:>7}")
 
    heading("Task 2: converting between UTC, Asia/Kolkata and America/New_York")
    t = datetime(2026, 11, 30, 18, 0, tzinfo=UTC)
    for z in (UTC, KOLKATA, NEW_YORK):
        print(f"  {z.key:<17}{fmt(t.astimezone(z))}")
    july = datetime(2026, 7, 15, 18, 0, tzinfo=UTC)
    print(f"  New York in July : {fmt(july.astimezone(NEW_YORK))}   (daylight saving)")
    print(f"  Kolkata in July  : {fmt(july.astimezone(KOLKATA))}   (no daylight saving)")
    print("naive versus aware:")
    naive = datetime(2026, 11, 30, 18, 0)
    print("  naive.tzinfo =", naive.tzinfo, "| naive.utcoffset() =", naive.utcoffset())
    print("  aware.tzinfo =", t.tzinfo, "| aware.utcoffset() =", t.utcoffset())
    print("  naive.replace(tzinfo=KOLKATA) -> same wall time, now labelled :", fmt(naive.replace(tzinfo=KOLKATA)))
    print("  aware.astimezone(KOLKATA)     -> same instant, different wall time:", fmt(t.astimezone(KOLKATA)))
 
    heading("Task 3: next working day")
    holidays = [date(2026, 12, 25), date(2026, 12, 26)]
    for d in (date(2026, 11, 26), date(2026, 11, 27), date(2026, 11, 28), date(2026, 12, 24)):
        n = next_working_day(d, holidays)
        print(f"  after {d:%a %d %b %Y} -> {n:%a %d %b %Y}")
 
    heading("Task 4: Optional return and guard clauses")
    found = find_invoice("INV-003", INVOICES)
    print("find_invoice('INV-003') ->", found.customer if found else None)
    print("find_invoice('INV-999') ->", find_invoice("INV-999", INVOICES))
    for iid in ("INV-001", "INV-004", "INV-006", "INV-008", "INV-999"):
        print(" ", collection_status(iid, INVOICES))
 
    heading("Task 5: overdue invoices, most days overdue first, then largest amount")
    for inv in overdue_report(INVOICES):
        print(f"  {inv.invoice_id}  {overdue_days(inv):>3} days  {inv.amount:>10,.2f}  {inv.customer}")
 
    heading("Boundary and time-zone cases (10)")
    run_cases()
