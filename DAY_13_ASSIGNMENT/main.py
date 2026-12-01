"""Day 13 - Set 3 : Attendance Report Generator"""
from dataclasses import dataclass, FrozenInstanceError
from datetime import datetime
 
 
# ---------- Task 1 and 5: Learner and Course ----------
class Learner:
    def __init__(self, learner_id, name):
        self.learner_id = learner_id
        self.name = name
 
    @staticmethod
    def is_valid_id(learner_id):
        """Task 5: static validator - 'L' followed by exactly three digits."""
        return (len(learner_id) == 4 and learner_id[0] == "L"
                and learner_id[1:].isdigit())
 
    @classmethod
    def from_dict(cls, data):
        """Task 5: alternative constructor from a dictionary."""
        learner_id = data["id"].strip().upper()
        if not cls.is_valid_id(learner_id):
            raise ValueError(f"invalid learner id: {data['id']!r}")
        return cls(learner_id, data["name"].strip().title())
 
    def __eq__(self, other):
        if not isinstance(other, Learner):
            return NotImplemented
        return self.learner_id == other.learner_id     # identity = id only
 
    def __hash__(self):
        return hash(self.learner_id)                    # same field as __eq__
 
    def __repr__(self):
        return f"Learner({self.learner_id!r}, {self.name!r})"
 
 
class Course:
    def __init__(self, code, title):
        self.code = code
        self.title = title
 
    def __eq__(self, other):
        if not isinstance(other, Course):
            return NotImplemented
        return self.code == other.code
 
    def __hash__(self):
        return hash(self.code)
 
    def __repr__(self):
        return f"Course({self.code!r}, {self.title!r})"
 
 
# ---------- Task 4: immutable record ----------
@dataclass(frozen=True)
class AttendanceRecord:
    learner_id: str
    name: str
    date: str
    status: str          # 'P' or 'A'
 
 
# ---------- Task 3: parse and validate with str methods ----------
def parse_line(line):
    """Return (record, None) or (None, reason)."""
    parts = line.strip().split("|")
    if len(parts) != 4:
        return None, f"expected 4 fields, found {len(parts)}"
    lid, name, date, status = (p.strip() for p in parts)
    if not Learner.is_valid_id(lid):
        return None, f"bad learner id {lid!r}"
    if not name.replace(" ", "").isalpha():
        return None, f"bad name {name!r}"
    try:
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        return None, f"bad date {date!r}"
    if status not in ("P", "A"):
        return None, f"bad status {status!r}"
    return AttendanceRecord(lid, name, date, status), None
 
 
# ---------- Task 2: report with the string API ----------
def build_report(title, rows):
    width = 46
    out = [title.center(width, "="), ""]
    out.append("ID".ljust(8) + "Name".ljust(14) + "Present".rjust(8) + "Total".rjust(7) + "%".rjust(9))
    out.append("-" * width)
    for lid, name, present, total in rows:
        pct = present / total * 100
        out.append(lid.ljust(8) + name.ljust(14) + str(present).rjust(8)
                   + str(total).rjust(7) + "{:>8.1f}%".format(pct))
    out.append("-" * width)
    tp = sum(r[2] for r in rows)
    tt = sum(r[3] for r in rows)
    out.append("{:<22}{:>8}{:>7}{:>8.1f}%".format("OVERALL", tp, tt, tp / tt * 100))
    out.append("=" * width)
    return "\n".join(out)
 
 
def heading(t):
    print(f"\n--- {t} ---")
 
 
if __name__ == "__main__":
    heading("Task 1: Learner and Course as dictionary keys")
    a1, a2 = Learner("L101", "Asha"), Learner("L101", "Asha R.")
    py, py2 = Course("PY101", "Python"), Course("PY101", "Python Basics")
    print("a1 == a2:", a1 == a2, "| hash equal:", hash(a1) == hash(a2))
    marks = {a1: 82}
    marks[a2] = 90                                  # same key, so it overwrites
    print("dict size after two equal keys:", len(marks), "->", marks)
    seats = {py: 30}
    print("lookup with another equal Course:", seats[py2])
    print("set of 4 learners with 2 repeated ids:",
          len({Learner("L101", "A"), Learner("L102", "B"), Learner("L101", "C"), Learner("L102", "D")}))
 
    heading("Task 3: parsing and validation")
    raw = """L101|Asha|2024-03-01|P
L101|Asha|2024-03-02|A
L102|Ravi Kumar|2024-03-01|P
L102|Ravi Kumar|2024-03-02|P
L103|Meena|2024-03-01|P
L103|Meena|2024-03-02|P
L103|Meena|2024-03-03|A
X999|Bad|2024-03-01|P
L104|Divya|2024-13-45|P
L105|Karthik|2024-03-01
L106|Priya|2024-03-01|Z
L107|R2D2|2024-03-01|P""".splitlines()
    records, bad = [], []
    for n, line in enumerate(raw, 1):
        rec, why = parse_line(line)
        if rec:
            records.append(rec)
        else:
            bad.append((n, line, why))
    print(f"valid: {len(records)}  malformed: {len(bad)}")
    for n, line, why in bad:
        print(f"  line {n:>2}: {line!r:<32} -> {why}")
 
    heading("Task 2: attendance report")
    stats = {}
    for r in records:
        present, total = stats.get((r.learner_id, r.name), (0, 0))
        stats[(r.learner_id, r.name)] = (present + (r.status == "P"), total + 1)
    rows = [(lid, name, p, t) for (lid, name), (p, t) in sorted(stats.items())]
    print(build_report(" ATTENDANCE REPORT - MARCH 2024 ", rows))
 
    heading("Task 4: frozen dataclass")
    rec = records[0]
    print(rec)
    try:
        rec.status = "A"
    except FrozenInstanceError as e:
        print("modification blocked ->", type(e).__name__ + ":", e)
 
    heading("Task 5: staticmethod and classmethod")
    for x in ("L101", "l101", "L10", "A101", "L1O1"):
        print(f"  is_valid_id({x!r}) -> {Learner.is_valid_id(x)}")
    ln = Learner.from_dict({"id": " l205 ", "name": "  karthik raja "})
    print("  from_dict ->", ln)
    try:
        Learner.from_dict({"id": "123", "name": "x"})
    except ValueError as e:
        print("  from_dict with bad id ->", e)
 
    heading("Strings are immutable")
    s = "L101"
    try:
        s[0] = "X"
    except TypeError as e:
        print("  s[0] = 'X' ->", e)
    t = s.replace("L", "X")
    print("  s =", s, "| s.replace(...) =", t, "| different objects:", s is not t)
