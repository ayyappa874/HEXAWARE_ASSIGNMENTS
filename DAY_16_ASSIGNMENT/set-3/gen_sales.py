"""Creates sales_data.csv: 120 orders (Jan-Jun 2026), 6 of them with a missing unit price."""
import csv
import random
from collections import defaultdict
from datetime import date, timedelta
 
HEADER = ["order_id", "customer_id", "region", "city", "order_date", "category", "quantity", "unit_price"]
CITIES = {"South": ["Chennai", "Coimbatore", "Madurai"], "West": ["Mumbai", "Pune"],
          "North": ["Delhi", "Jaipur"], "East": ["Kolkata"]}
PRICE_RANGE = {"Electronics": (1500, 15000), "Grocery": (50, 600), "Apparel": (300, 3000), "Furniture": (2000, 20000)}
MISSING_PRICE_AT = 6          # how many orders get a blank price
 
 
def generate(seed=16, n_orders=120, n_customers=25):
    rng = random.Random(seed)
    all_cities = [(r, c) for r, cs in CITIES.items() for c in cs]
    home = {f"C{i:03d}": rng.choice(all_cities) for i in range(1, n_customers + 1)}
    ids = list(home)
    weights = [rng.choice([1, 1, 2, 3, 5]) for _ in ids]
    days = sorted(rng.randint(0, 180) for _ in range(n_orders))
    rows = []
    for i, d in enumerate(days, start=1):
        cust = rng.choices(ids, weights)[0]
        region, city = home[cust]
        cat = rng.choice(list(PRICE_RANGE))
        lo, hi = PRICE_RANGE[cat]
        price = rng.randint(lo * 2, hi * 2) / 2            # multiples of 0.50 keep sums exact
        rows.append([f"S{i:04d}", cust, region, city, (date(2026, 1, 1) + timedelta(days=d)).isoformat(),
                     cat, rng.randint(1, 5), f"{price:.2f}"])
    for idx in rng.sample(range(n_orders), MISSING_PRICE_AT):
        rows[idx][7] = ""                                    # missing price
    return rows
 
 
def make_top_tie(rows):
    """Raise the 6th-ranked customer to the 5th-ranked customer's revenue, creating a tie at the top-5 cut."""
    rev = defaultdict(float)
    for r in rows:
        if r[7]:
            rev[r[1]] += int(r[6]) * float(r[7])
    ranked = sorted(rev, key=lambda c: -rev[c])
    c5, c6 = ranked[4], ranked[5]
    diff = rev[c5] - rev[c6]
    for r in rows:
        if r[1] == c6 and r[7] and (diff / int(r[6])) % 0.5 == 0:
            r[7] = f"{float(r[7]) + diff / int(r[6]):.2f}"
            return c5, c6
    return None, None
 
 
if __name__ == "__main__":
    rows = generate()
    print("tie between", make_top_tie(rows))
    with open("sales_data.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(HEADER)
        w.writerows(rows)
    print("wrote", len(rows), "orders")
