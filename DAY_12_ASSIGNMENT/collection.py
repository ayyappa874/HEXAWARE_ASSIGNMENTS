"""Task 4: monthly premium collection by region as a 2D list (list of lists)."""
 
REGIONS: list[str] = ["North", "South", "East", "West"]
MONTHS: list[str] = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"]
 
# rows = regions, columns = months; amounts in Rs thousand
COLLECTION: list[list[int]] = [
    [120, 135, 128, 142, 150, 160],     # North
    [98, 105, 110, 102, 115, 121],      # South
    [76, 80, 85, 90, 88, 95],           # East
    [110, 118, 125, 130, 138, 142],     # West
]
 
 
def row_totals(table: list[list[int]]) -> list[int]:
    """Total of each row (one total per region)."""
    totals: list[int] = []
    for row in table:
        total: int = 0
        for amount in row:
            total += amount
        totals.append(total)
    return totals
 
 
def column_totals(table: list[list[int]]) -> list[int]:
    """Total of each column (one total per month); the index runs across the rows."""
    totals: list[int] = [0] * len(table[0])
    for row in table:
        for month_index, amount in enumerate(row):
            totals[month_index] += amount
    return totals
 
 
def print_table(table: list[list[int]]) -> None:
    rows: list[int] = row_totals(table)
    columns: list[int] = column_totals(table)
    print(f"{'Region':<8}" + "".join(f"{month:>7}" for month in MONTHS) + f"{'Total':>9}")
    print(f"{'-' * (8 + 7 * len(MONTHS) + 9)}")
    for region, row, row_total in zip(REGIONS, table, rows):
        print(f"{region:<8}" + "".join(f"{amount:>7}" for amount in row) + f"{row_total:>9}")
    print(f"{'-' * (8 + 7 * len(MONTHS) + 9)}")
    print(f"{'Total':<8}" + "".join(f"{amount:>7}" for amount in columns) + f"{sum(rows):>9}")
    best_region: str = REGIONS[rows.index(max(rows))]
    best_month: str = MONTHS[columns.index(max(columns))]
    print(f"Best region: {best_region} ({max(rows)}); best month: {best_month} ({max(columns)}). "
          f"Amounts in Rs thousand.")
