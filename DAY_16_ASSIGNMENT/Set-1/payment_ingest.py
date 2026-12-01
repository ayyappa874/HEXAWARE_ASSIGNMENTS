"""Day 16 - Set 1 : Payment File Ingestion"""
import csv
from collections import Counter, defaultdict
from contextlib import contextmanager
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
 
ALLOWED_MODES = frozenset({"UPI", "CARD", "NETBANKING", "WALLET"})
MAX_AMOUNT = Decimal("1000000")
 
 
# ---------- Task 3: custom exception hierarchy ----------
class PaymentError(Exception):
    """Base class for every problem found in a payment row."""
 
 
class ValidationError(PaymentError):
    """The row itself is malformed or not allowed."""
 
 
class InvalidAmountError(ValidationError):          # Task 1: custom exception
    """Amount is not finite, not positive, or above the limit."""
 
 
class ReconciliationError(PaymentError):
    """Amount in the file does not match the settled amount."""
 
 
@dataclass(frozen=True)
class Payment:
    txn_id: str
    customer_id: str
    amount: Decimal
    mode: str
    settled: Decimal
 
 
@dataclass(frozen=True)
class Reject:
    line_no: int
    txn_id: str
    error_type: str
    reason: str
    cause: str            # class name of the chained original exception, or ""
 
 
# ---------- Task 2: context managers ----------
class AuditLog:
    """Class-based context manager: the log file is closed even if the body fails."""
 
    def __init__(self, path):
        self.path = path
        self._file = None
 
    def __enter__(self):
        self._file = open(self.path, "w", encoding="utf-8")
        return self
 
    def write(self, message):
        self._file.write(message + "\n")
 
    @property
    def closed(self):
        return self._file is None or self._file.closed
 
    def __exit__(self, exc_type, exc, tb):
        self._file.close()
        return False                                  # never swallow the exception
 
 
@contextmanager
def open_audit_log(path):
    """contextlib version of the same guarantee."""
    f = open(path, "w", encoding="utf-8")
    try:
        yield f
    finally:
        f.close()
 
 
# ---------- Task 1: parsing with raise ... from ... ----------
def parse_amount(text):
    try:
        value = Decimal(text.strip())
    except InvalidOperation as e:
        raise ValueError(f"{text!r} is not a number") from e          # chain the original cause
    if not value.is_finite() or value <= 0 or value > MAX_AMOUNT:
        raise InvalidAmountError(f"amount {text!r} must be above 0 and at most {MAX_AMOUNT}")
    return value
 
 
def parse_row(row):
    try:
        txn_id, customer = row["txn_id"], row["customer_id"]
        raw_amount, mode, raw_settled = row["amount"], row["payment_mode"], row["settled_amount"]
    except KeyError as e:
        raise ValidationError(f"missing column {e.args[0]!r}") from e   # KeyError handled and chained
    if not customer.strip():
        raise ValidationError("customer_id is blank")
    if mode not in ALLOWED_MODES:
        raise ValidationError(f"payment mode {mode!r} is not allowed")
    return Payment(txn_id, customer, parse_amount(raw_amount), mode, parse_amount(raw_settled))
 
 
def reconcile(p):
    if p.amount != p.settled:
        raise ReconciliationError(f"file amount {p.amount} but settled {p.settled} (difference {p.settled - p.amount:+})")
 
 
def cause_name(e):
    return type(e.__cause__).__name__ if e.__cause__ else ""
 
 
def ingest(path, audit):
    valid, rejects = [], []
    processed = 0
    with open(path, newline="", encoding="utf-8") as f:           # input file closed automatically too
        reader = csv.reader(f)
        header = next(reader)
        for line_no, fields in enumerate(reader, start=2):
            row = dict(zip(header, fields))                        # short rows simply lack a key
            txn = row.get("txn_id", "?")
            status = "OK"
            try:
                payment = parse_row(row)
                reconcile(payment)
            # Task 3: most specific first, base classes last
            except InvalidAmountError as e:
                status = "InvalidAmountError"
                rejects.append(Reject(line_no, txn, status, str(e), cause_name(e)))
            except ValidationError as e:
                status = "ValidationError"
                rejects.append(Reject(line_no, txn, status, str(e), cause_name(e)))
            except ReconciliationError as e:
                status = "ReconciliationError"
                rejects.append(Reject(line_no, txn, status, str(e), cause_name(e)))
            except ValueError as e:
                status = "ValueError"
                rejects.append(Reject(line_no, txn, status, str(e), cause_name(e)))
            else:
                valid.append(payment)                              # only runs when nothing was raised
            finally:
                processed += 1                                     # runs for every row
                audit.write(f"line {line_no:>3} {txn:<8} {status}")
    return valid, rejects, processed
 
 
# ---------- Task 5: comprehensions and Counter ----------
def build_summary(valid, rejects, processed):
    by_type = Counter(r.error_type for r in rejects)
    by_cause = Counter(r.cause for r in rejects if r.cause)
    totals = {m: sum((p.amount for p in valid if p.mode == m), Decimal("0"))
              for m in sorted({p.mode for p in valid})}
    lines_by_type = defaultdict(list)
    for r in rejects:
        lines_by_type[r.error_type].append(r.line_no)
    out = ["PAYMENT FILE ERROR SUMMARY", "=" * 50,
           f"rows read      : {processed}",
           f"rows accepted  : {len(valid)}",
           f"rows rejected  : {len(rejects)}", "",
           "Failures per error type", "-" * 50]
    out += [f"  {name:<22}{n:>4}   lines {lines_by_type[name]}" for name, n in by_type.most_common()]
    out += ["", "Original exception chained with 'raise ... from'", "-" * 50]
    out += [f"  {name:<22}{n:>4}" for name, n in by_cause.most_common()]
    out += ["", "Accepted amount per payment mode", "-" * 50]
    out += [f"  {m:<14}{t:>16,.2f}" for m, t in totals.items()]
    out += [f"  {'TOTAL':<14}{sum(totals.values(), Decimal('0')):>16,.2f}"]
    return "\n".join(out), by_type, totals
 
 
# ---------- Task 4: anti-patterns ----------
def total_amounts_bad(rows):                      # the "supplied snippet"
    total = 0
    for row in rows:
        try:
            total += float(row["amount"])
        except:                                    # anti-pattern 1: bare except
            pass                                   # anti-pattern 2: swallowed, nothing logged
    return total
 
 
def total_amounts_fixed(rows):
    total, problems = Decimal("0"), []
    for n, row in enumerate(rows, start=2):
        try:
            total += parse_amount(row["amount"])
        except (ValueError, InvalidAmountError, KeyError) as e:      # only what we expect
            problems.append((n, f"{type(e).__name__}: {e}"))         # reported, not hidden
    return total, problems
 
 
def heading(t):
    print(f"\n=== {t} ===")
 
 
if __name__ == "__main__":
    heading("Task 2: context manager guarantees the audit log is closed")
    with AuditLog("closed_demo.log") as log:
        log.write("inside the block")
        print("inside with  -> log.closed =", log.closed)
    print("after  with  -> log.closed =", log.closed)
    try:
        with AuditLog("closed_demo2.log") as log2:
            log2.write("about to fail")
            raise RuntimeError("unexpected failure inside the block")
    except RuntimeError as e:
        print("RuntimeError propagated:", e, "| log2.closed =", log2.closed)
    with open_audit_log("closed_demo3.log") as f:
        f.write("contextlib version\n")
    print("contextlib version closed:", f.closed)
 
    heading("Task 1 and 3: ingest the 200-row file")
    with AuditLog("audit.log") as audit:
        valid, rejects, processed = ingest("payments_input.csv", audit)
    print("audit log closed:", audit.closed)
    print(f"processed {processed} rows -> {len(valid)} valid, {len(rejects)} rejected")
    print("first reject of each kind (original cause chained with 'from'):")
    seen = set()
    for r in rejects:
        if r.error_type not in seen:
            seen.add(r.error_type)
            print(f"  line {r.line_no:>3} {r.txn_id} {r.error_type:<20} {r.reason}  [cause: {r.cause or 'none'}]")
    try:
        parse_row({"txn_id": "T", "customer_id": "C1"})
    except ValidationError as e:
        print("chain check: ValidationError.__cause__ ->", repr(e.__cause__))
 
    heading("Task 3: correct order of except blocks")
    def wrong_order():
        try:
            raise InvalidAmountError("demo")
        except PaymentError:                         # base class first: catches everything below
            return "caught by PaymentError (the specific handler below can never run)"
        except InvalidAmountError:
            return "caught by InvalidAmountError"
    def right_order():
        try:
            raise InvalidAmountError("demo")
        except InvalidAmountError:
            return "caught by InvalidAmountError"
        except PaymentError:
            return "caught by PaymentError"
    print("wrong order:", wrong_order())
    print("right order:", right_order())
    print("InvalidAmountError MRO:", [c.__name__ for c in InvalidAmountError.__mro__][:4])
 
    heading("Task 4: two anti-patterns removed")
    with open("payments_input.csv", newline="", encoding="utf-8") as f:
        sample = list(csv.DictReader(f))[:60]
    bad_total = total_amounts_bad(sample)
    good_total, problems = total_amounts_fixed(sample)
    print(f"bad  version total: {bad_total:,.2f}  (no error, no log: it skipped the unreadable rows silently and counted the negative amount)")
    print(f"fixed version total: {good_total:,.2f}  and reports {len(problems)} problem rows:")
    for n, msg in problems:
        print(f"  line {n:>3}: {msg}")
    def interrupted():
        raise KeyboardInterrupt
    def bare_except_hides_ctrl_c():
        try:
            interrupted()
        except:
            return "bare except SWALLOWED KeyboardInterrupt - the operator cannot stop the job"
    def specific_except_lets_it_through():
        try:
            interrupted()
        except (ValueError, KeyError):
            return "handled"
    print(bare_except_hides_ctrl_c())
    try:
        specific_except_lets_it_through()
    except KeyboardInterrupt:
        print("specific except: KeyboardInterrupt propagated as it should")
 
    heading("Task 5: comprehensions and Counter -> error summary report")
    report, by_type, totals = build_summary(valid, rejects, processed)
    print(report)
 
    with open("valid_payments.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["txn_id", "customer_id", "amount", "payment_mode"])
        w.writerows([(p.txn_id, p.customer_id, p.amount, p.mode) for p in valid])
    with open("rejected_rows.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["line_no", "txn_id", "error_type", "reason", "chained_cause"])
        w.writerows([(r.line_no, r.txn_id, r.error_type, r.reason, r.cause) for r in rejects])
    with open("error_summary.txt", "w", encoding="utf-8") as f:
        f.write(report + "\n")
    print("\nfiles written: valid_payments.csv, rejected_rows.csv, error_summary.txt, audit.log")
 
    assert processed == 200 and len(valid) + len(rejects) == 200
    assert sum(by_type.values()) == len(rejects) == 36
