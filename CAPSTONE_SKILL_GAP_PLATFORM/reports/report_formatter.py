"""Console table and report formatters for R1–R3, skill gaps, and audit logs."""

from typing import Any, Dict, List, Sequence


def format_table(headers: Sequence[str], rows: Sequence[Sequence[Any]]) -> str:
    """Render an aligned ASCII table from headers and row values."""
    str_rows = [[str(cell) if cell is not None else "-" for cell in row] for row in rows]
    widths = [len(str(h)) for h in headers]
    for row in str_rows:
        for idx, cell in enumerate(row):
            if idx < len(widths):
                widths[idx] = max(widths[idx], len(cell))

    sep = "+-" + "-+-".join("-" * w for w in widths) + "-+"
    header_line = "| " + " | ".join(
        str(h).ljust(widths[i]) for i, h in enumerate(headers)
    ) + " |"

    lines = [sep, header_line, sep]
    if not str_rows:
        lines.append("| " + "No records found.".ljust(len(sep) - 4) + " |")
    else:
        for row in str_rows:
            padded = [
                (row[i] if i < len(row) else "").ljust(widths[i])
                for i in range(len(headers))
            ]
            lines.append("| " + " | ".join(padded) + " |")
    lines.append(sep)
    return "\n".join(lines)


def format_skill_gap_detail(report: Dict[str, Any]) -> str:
    """Format an individual FR3 skill-gap report with recommended courses."""
    lines = [
        f"Employee     : {report['employee_code']} - {report['employee_name']} ({report['email']})",
        f"Current Role : {report['current_role']}",
        f"Target Role  : {report['target_role']}",
        f"Total Gap    : {report['total_gap_score']}",
        f"Missing      : {', '.join(report['missing_skills']) if report['missing_skills'] else 'None'}",
        "",
        format_table(
            ["Skill", "Current", "Required", "Gap", "Missing?"],
            [
                [
                    s["skill_name"],
                    s["current_level"],
                    s["required_level"],
                    s["gap"],
                    "YES" if s["is_missing"] else "NO",
                ]
                for s in report["skills"]
            ],
        ),
    ]

    rec_courses = report.get("recommended_courses", [])
    lines.append("")
    lines.append("Recommended Courses for Weak/Missing Skills:")
    lines.append(
        format_table(
            ["Code", "Course Title", "Skill Covered", "Seats Left"],
            [
                [
                    c["course_code"],
                    c["title"],
                    c["skill_name"],
                    c["available_seats"],
                ]
                for c in rec_courses
            ],
        )
    )
    return "\n".join(lines)


def format_r1_report(rows: List[Dict[str, Any]]) -> str:
    """Format R1 – Skill Gap per Employee."""
    return format_table(
        ["Code", "Employee", "Target Role", "Skill", "Current", "Required", "Gap", "Total Gap"],
        [
            [
                r["employee_code"],
                r["employee_name"],
                r["target_role"],
                r["skill_name"],
                r["current_level"],
                r["required_level"],
                r["gap"],
                r["total_gap_score"],
            ]
            for r in rows
        ],
    )


def format_r2_report(rows: List[Dict[str, Any]]) -> str:
    """Format R2 – Course Completion Rate."""
    return format_table(
        ["Code", "Course Name", "Total", "Completed", "Active", "Waitlisted", "Completion %"],
        [
            [
                r["course_code"],
                r["course_name"],
                r["total_enrolments"],
                r["completed_enrolments"],
                r["active_enrolments"],
                r["waitlisted_enrolments"],
                f"{r['completion_percentage']}%",
            ]
            for r in rows
        ],
    )


def format_r3_report(rows: List[Dict[str, Any]]) -> str:
    """Format R3 – Most Required Skills Across Roles."""
    return format_table(
        ["Rank", "Skill Name", "Category", "Roles Requiring", "Avg Required Level"],
        [
            [
                r["skill_rank"],
                r["skill_name"],
                r["category"],
                r["roles_requiring_skill"],
                r["avg_required_proficiency"],
            ]
            for r in rows
        ],
    )


def format_activity_logs(docs: List[Dict[str, Any]]) -> str:
    """Format MongoDB activity_logs documents into a readable table."""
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
    """Format MongoDB aggregation operation counts."""
    return format_table(
        ["Operation Name", "Count"],
        [[r["operation_name"], r["count"]] for r in rows],
    )
