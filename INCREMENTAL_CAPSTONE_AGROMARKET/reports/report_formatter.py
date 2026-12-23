"""Console ASCII table formatters for AgroMarket R1-R3 reports and audit logs."""

from typing import Any, Dict, List, Sequence


def format_table(headers: Sequence[str], rows: Sequence[Sequence[Any]]) -> str:
    """Render headers and rows into an aligned ASCII box table."""
    str_rows = [[str(cell) if cell is not None else "-" for cell in row] for row in rows]
    widths = [len(str(h)) for h in headers]
    for row in str_rows:
        for idx, cell in enumerate(row):
            if idx < len(widths):
                widths[idx] = max(widths[idx], len(cell))

    sep = "+-" + "-+-".join("-" * w for w in widths) + "-+"
    header_line = "| " + " | ".join(str(h).ljust(widths[i]) for i, h in enumerate(headers)) + " |"

    lines = [sep, header_line, sep]
    if not str_rows:
        lines.append("| " + "No records found.".ljust(len(sep) - 4) + " |")
    else:
        for row in str_rows:
            padded = [(row[i] if i < len(row) else "").ljust(widths[i]) for i in range(len(headers))]
            lines.append("| " + " | ".join(padded) + " |")
    lines.append(sep)
    return "\n".join(lines)


def format_r1_farmer_sales(rows: List[Dict[str, Any]]) -> str:
    """Format R1 – Farmer Revenue & Sales Performance."""
    return format_table(
        ["Farmer ID", "Farmer Name", "Produce", "Batches", "Units Sold", "Revenue (INR)"],
        [
            [
                r["farmer_id"],
                r["farmer_name"],
                r["produce_count"],
                r["batch_count"],
                f"{r['total_quantity_sold']:.2f}",
                f"{r['total_revenue']:.2f}",
            ]
            for r in rows
        ],
    )


def format_r2_inventory_risk(rows: List[Dict[str, Any]]) -> str:
    """Format R2 – Batch Inventory & Expiry Risk."""
    return format_table(
        ["Batch", "Produce", "Farmer", "Avail", "Reserved", "Util %", "Days Left", "Risk"],
        [
            [
                r["batch_id"],
                r["produce_name"],
                r["farmer_name"],
                f"{r['available_quantity']:.1f}",
                f"{r['reserved_quantity']:.1f}",
                f"{r['utilization_pct']:.1f}%",
                r["days_to_expiry"] if r["days_to_expiry"] is not None else "-",
                r["risk_level"],
            ]
            for r in rows
        ],
    )


def format_r3_produce_demand(rows: List[Dict[str, Any]]) -> str:
    """Format R3 – Top Produce Demand Ranking."""
    return format_table(
        ["Rank", "Produce", "Category", "Lines", "Units Ordered", "Avg Price", "Gross Sales"],
        [
            [
                r["demand_rank"],
                r["produce_name"],
                r["category"],
                r["order_lines_count"],
                f"{r['total_units_ordered']:.1f}",
                f"{r['avg_unit_price']:.2f}",
                f"{r['gross_sales_value']:.2f}",
            ]
            for r in rows
        ],
    )


def format_activity_logs(docs: List[Dict[str, Any]]) -> str:
    """Format MongoDB activity_logs documents."""
    return format_table(
        ["Timestamp (UTC)", "Operation", "Record ID", "Performed By", "Details"],
        [
            [
                d["timestamp"].strftime("%Y-%m-%d %H:%M:%S")
                if hasattr(d.get("timestamp"), "strftime")
                else d.get("timestamp"),
                d.get("operation_name"),
                d.get("record_id"),
                d.get("performed_by"),
                str(d.get("details", {})),
            ]
            for d in docs
        ],
    )


def format_operation_counts(rows: List[Dict[str, Any]]) -> str:
    """Format MongoDB $group operation counts."""
    return format_table(["Operation Name", "Count"], [[r["operation_name"], r["count"]] for r in rows])
