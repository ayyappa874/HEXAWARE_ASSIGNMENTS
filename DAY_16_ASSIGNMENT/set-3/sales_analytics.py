"""Day 16 - Set 3 : Sales Analytics and SQL Reconciliation"""
import csv
import sqlite3
import statistics
from collections import Counter
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from itertools import filterfalse, groupby, tee
 
ZERO = Decimal("0")
CENT = Decimal("0.01")
HIGH_VALUE = Decimal("5000")
 
 
# ---------- Task 3: custom exception ----------
class DataQualityError(Exception):
    """A sales record cannot be used (for example, its price is missing)."""
 
 
@dataclass(frozen=True)
class Order:
    order_id: str
    customer_id: str
    region: str
    city: str
    order_date: date
    category: str
    quantity: int
    unit_price: Decimal
 
    @property
    def value(self):
        return self.quantity * self.unit_price
 
 
def parse_row(row):
    if not row["unit_price"].strip():
        raise DataQualityError(f"order {row['order_id']}: missing unit_price")
    return Order(row["order_id"], row["customer_id"], row["region"], row["city"],
                 date.fromisoformat(row["order_date"]), row["category"], int(row["quantity"]),
                 Decimal(row["unit_price"]))
 
 
def load_orders(path, rejects):
    """Generator: yields valid orders, records bad ones in `rejects`, never stops early."""
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            try:
                yield parse_row(row)
            except DataQualityError as e:
                rejects.append(str(e))
 
 
def money(x):
    return x.quantize(CENT, rounding=ROUND_HALF_UP)       # same rule as SQL ROUND
 
 
# ---------- Task 1: six analytics functions ----------
def revenue_per_category(orders):                          # dict comprehension + generator expression
    return {c: money(sum((o.value for o in orders if o.category == c), ZERO))
            for c in sorted({o.category for o in orders})}
 
 
def top_customers(orders, n=5):                            # Counter
    revenue = Counter()
    for o in orders:
        revenue[o.customer_id] += o.value
    return [(c, money(v)) for c, v in revenue.most_common(n)]
 
 
def top_customers_deterministic(orders, n=5):              # explicit tie-break: revenue desc, then customer id
    revenue = Counter()
    for o in orders:
        revenue[o.customer_id] += o.value
    return [(c, money(v)) for c, v in sorted(revenue.items(), key=lambda kv: (-kv[1], kv[0]))[:n]]
 
 
def split_high_low(orders, threshold=HIGH_VALUE):          # itertools.tee + filter / filterfalse
    for_high, for_low = tee(orders)
    is_high = lambda o: o.value >= threshold
    return list(filter(is_high, for_high)), list(filterfalse(is_high, for_low))
 
 
def monthly_sales(orders):                                 # itertools.groupby on sorted data
    month = lambda o: o.order_date.strftime("%Y-%m")
    return {m: money(sum((o.value for o in grp), ZERO))
            for m, grp in groupby(sorted(orders, key=month), key=month)}
 
 
def repeat_customers(orders):                              # Counter + comprehension
    counts = Counter(o.customer_id for o in orders)
    return {c: n for c, n in sorted(counts.items()) if n > 1}
 
 
def average_basket(orders):                                # statistics.mean (Task 2)
    return money(statistics.mean(o.value for o in orders))
 
 
# ---------- Task 2: multi-level grouping with nested dictionary comprehensions ----------
def orders_by_region_city(orders):
    return {r: {c: sum(1 for o in orders if o.region == r and o.city == c)
                for c in sorted({o.city for o in orders if o.region == r})}
            for r in sorted({o.region for o in orders})}
 
 
# ---------- Task 4: equivalent SQL (run on SQLite here; T-SQL versions are in the document) ----------
SQL = {
    "revenue per category": ("SELECT category, ROUND(SUM(quantity * unit_price), 2) FROM sales "
                             "GROUP BY category ORDER BY category"),
    "top 5 customers": ("SELECT customer_id, ROUND(SUM(quantity * unit_price), 2) AS rev FROM sales "
                        "GROUP BY customer_id ORDER BY rev DESC LIMIT 5"),
    "high / low split": ("SELECT CASE WHEN quantity * unit_price >= 5000 THEN 'high' ELSE 'low' END AS band, "
                         "COUNT(*) FROM sales GROUP BY band ORDER BY band"),
    "monthly sales": ("SELECT strftime('%Y-%m', order_date), ROUND(SUM(quantity * unit_price), 2) FROM sales "
                      "GROUP BY 1 ORDER BY 1"),
    "repeat customers": ("SELECT customer_id, COUNT(*) FROM sales GROUP BY customer_id "
                         "HAVING COUNT(*) > 1 ORDER BY customer_id"),
    "average basket": "SELECT ROUND(AVG(quantity * unit_price), 2) FROM sales",
    "orders by region/city": ("SELECT region, city, COUNT(*) FROM sales GROUP BY region, city "
                              "ORDER BY region, city"),
}
SQL_FIXED = {                                              # same reports, NULL prices excluded / ties broken
    "top 5 customers": ("SELECT customer_id, ROUND(SUM(quantity * unit_price), 2) AS rev FROM sales "
                        "GROUP BY customer_id ORDER BY rev DESC, customer_id LIMIT 5"),
    "high / low split": ("SELECT CASE WHEN quantity * unit_price >= 5000 THEN 'high' ELSE 'low' END AS band, "
                         "COUNT(*) FROM sales WHERE unit_price IS NOT NULL GROUP BY band ORDER BY band"),
    "repeat customers": ("SELECT customer_id, COUNT(unit_price) FROM sales GROUP BY customer_id "
                         "HAVING COUNT(unit_price) > 1 ORDER BY customer_id"),
    "orders by region/city": ("SELECT region, city, COUNT(unit_price) FROM sales GROUP BY region, city "
                              "ORDER BY region, city"),
}
 
 
def load_sqlite(path):
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE sales (order_id TEXT, customer_id TEXT, region TEXT, city TEXT, "
               "order_date TEXT, category TEXT, quantity INTEGER, unit_price REAL)")
    with open(path, newline="", encoding="utf-8") as f:
        rows = [(r["order_id"], r["customer_id"], r["region"], r["city"], r["order_date"], r["category"],
                 int(r["quantity"]), float(r["unit_price"]) if r["unit_price"].strip() else None)
                for r in csv.DictReader(f)]
    db.executemany("INSERT INTO sales VALUES (?,?,?,?,?,?,?,?)", rows)
    return db
 
 
def sql_rows(db, query):
    return [tuple(round(x, 2) if isinstance(x, float) else x for x in row) for row in db.execute(query)]
 
 
def python_as_rows(name, orders):
    if name == "revenue per category":
        return [(c, float(v)) for c, v in revenue_per_category(orders).items()]
    if name == "top 5 customers":
        return [(c, float(v)) for c, v in top_customers(orders)]
    if name == "high / low split":
        high, low = split_high_low(orders)
        return [("high", len(high)), ("low", len(low))]
    if name == "monthly sales":
        return [(m, float(v)) for m, v in monthly_sales(orders).items()]
    if name == "repeat customers":
        return list(repeat_customers(orders).items())
    if name == "average basket":
        return [(float(average_basket(orders)),)]
    if name == "orders by region/city":
        return [(r, c, n) for r, cs in orders_by_region_city(orders).items() for c, n in cs.items()]
 
 
def heading(t):
    print(f"\n=== {t} ===")
 
 
if __name__ == "__main__":
    PATH = "sales_data.csv"
    rejects = []
    orders = list(load_orders(PATH, rejects))
 
    heading("Task 3: DataQualityError, pipeline continues")
    with open(PATH, newline="", encoding="utf-8") as f:
        total_rows = sum(1 for _ in csv.DictReader(f))
    print(f"rows in file: {total_rows} | valid orders: {len(orders)} | rejected: {len(rejects)}")
    for msg in rejects:
        print("  DataQualityError:", msg)
    try:
        parse_row({"order_id": "S9999", "unit_price": " ", "customer_id": "", "region": "", "city": "",
                   "order_date": "2026-01-01", "category": "", "quantity": "1"})
    except DataQualityError as e:
        print("raised and caught directly:", e)
    print("the generator kept yielding after each bad row, so all", len(orders), "valid rows were processed")
 
    heading("Task 1: six analytics functions")
    print("1. revenue per category:")
    for c, v in revenue_per_category(orders).items():
        print(f"   {c:<12}{v:>14,.2f}")
    print("2. top 5 customers:")
    for c, v in top_customers(orders):
        print(f"   {c}{v:>14,.2f}")
    high, low = split_high_low(orders)
    print(f"3. high-value (>= 5,000): {len(high)} orders, revenue {sum((o.value for o in high), ZERO):,.2f} | "
          f"low-value: {len(low)} orders, revenue {sum((o.value for o in low), ZERO):,.2f}")
    print("4. monthly sales:")
    for m, v in monthly_sales(orders).items():
        print(f"   {m}{v:>14,.2f}")
    rep = repeat_customers(orders)
    print(f"5. repeat customers: {len(rep)} of {len({o.customer_id for o in orders})} customers; most orders: "
          f"{Counter(rep).most_common(3)}")
    print(f"6. average basket: {average_basket(orders):,.2f}")
 
    heading("Task 2: statistics.mean and region -> city -> order count")
    print("mean order value (statistics.mean on Decimals):", statistics.mean(o.value for o in orders))
    print("median order value:", statistics.median(o.value for o in orders))
    nested = orders_by_region_city(orders)
    for r, cities in nested.items():
        print(f"  {r:<6}{cities}")
    print("sum of all counts:", sum(n for cs in nested.values() for n in cs.values()))
 
    heading("Task 4: comparison with the SQL results")
    db = load_sqlite(PATH)
    diffs = []
    for name, query in SQL.items():
        py, sq = python_as_rows(name, orders), sql_rows(db, query)
        if py == sq:
            print(f"MATCH     {name}")
        else:
            print(f"DIFFERENT {name}")
            only_py = [r for r in py if r not in sq]
            only_sql = [r for r in sq if r not in py]
            print(f"            Python only: {only_py[:6]}")
            print(f"            SQL only   : {only_sql[:6]}")
            fixed = SQL_FIXED.get(name)
            if name == "top 5 customers":
                py_fixed = [(c, float(v)) for c, v in top_customers_deterministic(orders)]
                ok = sql_rows(db, fixed) == py_fixed
                print(f"            after adding the same tie-break (revenue DESC, customer_id) to both -> "
                      f"{'MATCH' if ok else 'still different'}: {py_fixed[-1]}")
            elif fixed:
                ok = sql_rows(db, fixed) == py
                print(f"            after excluding NULL prices in SQL -> {'MATCH' if ok else 'still different'}")
            diffs.append(name)
    print("reports that differed:", diffs)
 
    rev = Counter()
    for o in orders:
        rev[o.customer_id] += o.value
    ranked = rev.most_common(7)
    print("customers ranked 4 to 7 (note the tie for 5th place):", [(c, float(v)) for c, v in ranked[3:7]])
    null_rows = db.execute("SELECT order_id, customer_id, city FROM sales WHERE unit_price IS NULL").fetchall()
    print("orders with NULL price in SQL:", null_rows)
 
    heading("Rounding rule: Python round() versus SQL ROUND")
    for x in (0.5, 1.5, 2.5, 0.125, 0.375):
        sql_val = db.execute("SELECT ROUND(?, 2)" if x not in (0.5, 1.5, 2.5) else "SELECT ROUND(?)", (x,)).fetchone()[0]
        py_val = round(x, 2) if x not in (0.5, 1.5, 2.5) else round(x)
        half_up = Decimal(str(x)).quantize(CENT if x not in (0.5, 1.5, 2.5) else Decimal("1"), rounding=ROUND_HALF_UP)
        print(f"  value {x:<6} Python round() -> {py_val:<6} SQL ROUND -> {sql_val:<6} Decimal ROUND_HALF_UP -> {half_up}")
