"""Creates payments_input.csv: 200 settlement rows, 36 of them deliberately bad."""
import csv
import random
 
rng = random.Random(16)
MODES = ["UPI", "CARD", "NETBANKING", "WALLET"]
HEADER = ["txn_id", "customer_id", "amount", "payment_mode", "settled_amount"]
 
BAD_TEXT   = {7: "12O.50", 31: "abc", 58: "", 90: "1,200.00", 120: "\u20b9500", 149: "--5", 171: "5e", 188: "N/A"}
BAD_RANGE  = {15: "0.00", 44: "-250.00", 73: "1500000.00", 102: "NaN", 133: "-0.01", 160: "0", 181: "2000000", 195: "Infinity"}
BAD_MODE   = {22: "CRYPTO", 66: "CHEQUE", 109: "", 154: "BARTER", 176: "upi"}
BLANK_CUST = {38, 97, 142, 190}
SHORT_ROWS = {11, 53, 127, 166, 199}            # settled_amount column missing
MISMATCH   = {27: "-10.00", 81: "-0.01", 115: "+250.00", 147: "-1.00", 174: "+75.50", 192: "-500.00"}
 
rows = []
for i in range(1, 201):
    amount = f"{rng.randint(500, 250000) / 100:.2f}"
    row = [f"TXN{i:04d}", f"C{rng.randint(1, 60):03d}", amount, rng.choice(MODES), amount]
    if i in BAD_TEXT:
        row[2] = row[4] = BAD_TEXT[i]
    if i in BAD_RANGE:
        row[2] = row[4] = BAD_RANGE[i]
    if i in BAD_MODE:
        row[3] = BAD_MODE[i]
    if i in BLANK_CUST:
        row[1] = ""
    if i in MISMATCH:
        row[4] = f"{float(amount) + float(MISMATCH[i]):.2f}"
    if i in SHORT_ROWS:
        row = row[:4]
    rows.append(row)
 
with open("payments_input.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(HEADER)
    w.writerows(rows)
print("wrote", len(rows), "rows")
