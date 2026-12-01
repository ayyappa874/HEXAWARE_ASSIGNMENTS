"""Set 3 - Course Waitlist"""
import heapq
from dataclasses import dataclass
from datetime import datetime, timedelta
from functools import cmp_to_key, total_ordering
from itertools import count
from typing import Iterator
 
# ---------- Task 5: frozenset of mandatory prerequisites ----------
PREREQUISITES = {
    "PY201": frozenset({"PY101"}),
    "DS201": frozenset({"PY101", "ST101"}),
    "ML301": frozenset({"PY101", "ST101", "DS101"}),
}
CAPACITY = {"PY201": 3, "DS201": 3, "ML301": 2}
 
 
@dataclass(frozen=True)
class Learner:
    learner_id: str
    name: str
    seniority: int            # years with the provider: more = more senior
    score: int
    completed: frozenset
 
 
@dataclass(frozen=True)
class Registration:
    learner: Learner
    course: str
    registered_at: datetime
 
    @property
    def dup_key(self):
        return (self.learner.learner_id, self.course)
 
 
def check_eligibility(reg):
    required = PREREQUISITES[reg.course]
    missing = required - reg.learner.completed            # set difference
    return required <= reg.learner.completed, missing     # subset test
 
 
# ---------- Task 2: duplicates ----------
def remove_duplicates(regs):
    seen = set()
    kept = []
    for r in sorted(regs, key=lambda r: r.registered_at):   # earliest first
        if r.dup_key not in seen:
            seen.add(r.dup_key)
            kept.append(r)
    return kept
 
 
# ---------- Task 1: heapq waitlist ----------
class CourseWaitlist:
    def __init__(self, course, capacity):
        self.course = course
        self.capacity = capacity
        self.roster = []                  # confirmed seats
        self._heap = []                   # waiting learners
        self._seq = count()               # final tie-breaker
 
    def register(self, reg):
        # min-heap: smaller tuple = served first.
        # -seniority puts senior learners first; then earlier registration; then arrival order.
        heapq.heappush(self._heap,
                       (-reg.learner.seniority, reg.registered_at, next(self._seq), reg))
 
    def fill_seats(self):
        while len(self.roster) < self.capacity and self._heap:
            self.roster.append(heapq.heappop(self._heap)[-1])
 
    def cancel(self, learner_id):
        self.roster = [r for r in self.roster if r.learner.learner_id != learner_id]
        before = len(self.roster)
        self.fill_seats()                                    # promote from waitlist
        return self.roster[before:]
 
    @property
    def waiting(self):
        return [item[-1] for item in sorted(self._heap)]
 
 
# ---------- Task 3: sort the roster ----------
def key_sort(entries):
    # course A-Z, score high-to-low, name A-Z
    return sorted(entries, key=lambda r: (r.course, -r.learner.score, r.learner.name))
 
 
@total_ordering
class RosterEntry:
    """Comparator-style: the ordering lives in the object's own __lt__/__eq__."""
 
    def __init__(self, reg):
        self.reg = reg
 
    def _k(self):
        return (self.reg.course, -self.reg.learner.score, self.reg.learner.name)
 
    def __eq__(self, other):
        return self._k() == other._k()
 
    def __lt__(self, other):
        return self._k() < other._k()
 
 
def comparator(a, b):                      # classic cmp function for cmp_to_key
    ka = (a.course, -a.learner.score, a.learner.name)
    kb = (b.course, -b.learner.score, b.learner.name)
    return (ka > kb) - (ka < kb)
 
 
# ---------- Task 4: generator that yields batches lazily ----------
def batches(entries, size):
    for start in range(0, len(entries), size):
        print(f"    [generator] building batch starting at index {start}")
        yield [r.learner.name for r in entries[start:start + size]]
 
 
def heading(t):
    print(f"\n=== {t} ===")
 
 
L = {x.learner_id: x for x in [
    Learner("L01", "Asha",    6, 88, frozenset({"PY101", "ST101", "DS101"})),
    Learner("L02", "Ravi",    2, 74, frozenset({"PY101", "ST101"})),
    Learner("L03", "Meena",   8, 91, frozenset({"PY101", "ST101", "DS101"})),
    Learner("L04", "Karthik", 1, 67, frozenset({"PY101"})),
    Learner("L05", "Divya",   4, 82, frozenset({"PY101", "ST101"})),
    Learner("L06", "Priya",   3, 79, frozenset({"PY101", "ST101"})),
    Learner("L07", "Arun",    5, 85, frozenset({"PY101", "ST101", "DS101"})),
    Learner("L08", "Sneha",   2, 90, frozenset({"PY101", "ST101"})),
    Learner("L09", "Vikram",  7, 70, frozenset({"PY101", "ST101", "DS101"})),
    Learner("L10", "Lakshmi", 1, 76, frozenset({"ST101"})),
    Learner("L11", "Naveen",  3, 88, frozenset({"PY101", "ST101"})),
    Learner("L12", "Pooja",   6, 93, frozenset({"PY101", "ST101", "DS101"})),
]}
T0 = datetime(2024, 4, 1, 9, 0)
RAW = [  # (learner, course, minutes after T0)
    ("L01", "PY201", 0), ("L02", "PY201", 30), ("L04", "PY201", 60), ("L06", "PY201", 90),
    ("L08", "PY201", 100), ("L10", "PY201", 120), ("L02", "PY201", 200),            # dup of L02
    ("L03", "PY201", 15),
    ("L05", "DS201", 20), ("L06", "DS201", 40), ("L07", "DS201", 70), ("L09", "DS201", 80),
    ("L11", "DS201", 110), ("L12", "DS201", 130), ("L07", "DS201", 10),              # dup of L07, earlier
    ("L01", "ML301", 25), ("L03", "ML301", 35), ("L07", "ML301", 55), ("L12", "ML301", 65),
    ("L09", "ML301", 75), ("L02", "ML301", 85), ("L05", "ML301", 95), ("L12", "ML301", 300),  # dup of L12
]
REGS = [Registration(L[i], c, T0 + timedelta(minutes=m)) for i, c, m in RAW]
 
 
if __name__ == "__main__":
    heading("Input: raw registrations")
    print(f"{len(REGS)} registrations received")
    for c in CAPACITY:
        print(f"  {c}: {sum(r.course == c for r in REGS)} registrations, {CAPACITY[c]} seats, prerequisites {sorted(PREREQUISITES[c])}")
 
    heading("Task 5: frozenset prerequisites and eligibility")
    eligible, rejected = [], []
    for r in REGS:
        ok, missing = check_eligibility(r)
        (eligible if ok else rejected).append((r, missing))
    for r, missing in rejected:
        print(f"  not eligible: {r.learner.name:<8}{r.course}  missing {sorted(missing)}")
    print(f"eligible: {len(eligible)}  rejected: {len(rejected)}")
    print("frozenset is hashable (can be a dict key):", hash(PREREQUISITES['PY201']) is not None)
    try:
        PREREQUISITES["PY201"].add("X")
    except AttributeError as e:
        print("cannot be changed ->", e)
    regs = [r for r, _ in eligible]
 
    heading("Task 2: remove duplicate registrations (same learner + course)")
    unique = remove_duplicates(regs)
    removed = len(regs) - len(unique)
    print(f"before: {len(regs)}  after: {len(unique)}  duplicates removed: {removed}")
    kept_keys = {r.dup_key: r for r in unique}
    for r in regs:
        if kept_keys[r.dup_key] is not r:
            print(f"  dropped {r.learner.name} {r.course} at {r.registered_at:%d %b %H:%M}; kept the one at {kept_keys[r.dup_key].registered_at:%d %b %H:%M}")
 
    heading("Task 1: heapq waitlist (senior first, then earlier registration)")
    lists = {c: CourseWaitlist(c, CAPACITY[c]) for c in CAPACITY}
    for r in unique:
        lists[r.course].register(r)
    for c, wl in lists.items():
        wl.fill_seats()
        print(f"{c} ({wl.capacity} seats)")
        for r in wl.roster:
            print(f"  seat    : {r.learner.name:<8} seniority {r.learner.seniority}  registered {r.registered_at:%d %b %H:%M}")
        for r in wl.waiting:
            print(f"  waiting : {r.learner.name:<8} seniority {r.learner.seniority}  registered {r.registered_at:%d %b %H:%M}")
    wl = lists["ML301"]
    gone = wl.roster[0]
    promoted = wl.cancel(gone.learner.learner_id)
    print(f"-- {gone.learner.name} cancels ML301 -> promoted: {[r.learner.name for r in promoted]}")
    print("   ML301 roster now:", [r.learner.name for r in wl.roster])
    tie = CourseWaitlist("TIE", 1)
    tie.register(Registration(L["L11"], "TIE", T0))       # seniority 3, same time
    tie.register(Registration(L["L06"], "TIE", T0))       # seniority 3, same time
    print("tie on seniority AND time -> arrival order decides:", [r.learner.name for r in tie.waiting],
          "(the counter stops Python from comparing two Registration objects, which would raise TypeError)")
 
    heading("Task 3: sort the final roster by course, score (high first), name")
    roster = [r for wl in lists.values() for r in wl.roster]
    by_key = key_sort(roster)
    by_total_ordering = [e.reg for e in sorted(RosterEntry(r) for r in roster)]
    by_cmp = sorted(roster, key=cmp_to_key(comparator))
    for r in by_key:
        print(f"  {r.course}  score {r.learner.score}  {r.learner.name}")
    print("key function == total_ordering approach:", by_key == by_total_ordering)
    print("key function == cmp_to_key approach    :", by_key == by_cmp)
    e1, e2 = RosterEntry(by_key[0]), RosterEntry(by_key[1])
    print("total_ordering gives <, <=, >, >=:", e1 < e2, e1 <= e2, e1 > e2, e1 >= e2)
 
    heading("Task 4: generator yields the roster one batch at a time")
    gen = batches(by_key, 3)
    print("generator created; nothing has run yet:", type(gen).__name__)
    print("first next():", next(gen))
    print("second next():", next(gen))
    print("remaining batches via for loop:")
    for i, batch in enumerate(gen, start=3):
        print(f"  batch {i}:", batch)
