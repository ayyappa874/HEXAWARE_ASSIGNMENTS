"""Day 16 - Set 2 : Server Log Analytics"""
import json
import os
import random
import time
import tracemalloc
from collections import defaultdict
from datetime import datetime
from functools import reduce
from itertools import chain, groupby, islice
from typing import NamedTuple
 
from gen_logs import write_log
 
LEVELS = {"DEBUG", "INFO", "WARN", "ERROR"}
 
 
class LogRecord(NamedTuple):
    ts: datetime
    level: str
    service: str
    ms: int
    message: str
 
 
# ---------- Task 1: lazy generator with in-pipeline error handling ----------
def parse_line(line):
    """Return a LogRecord or raise ValueError describing what is wrong."""
    parts = line.split(None, 5)
    if len(parts) < 6:
        raise ValueError(f"expected 6 fields, found {len(parts)}")
    date, clock, level, service, ms, message = parts
    ts = datetime.fromisoformat(f"{date} {clock}")                    # raises ValueError itself
    if level not in LEVELS:
        raise ValueError(f"unknown level {level!r}")
    if not (ms.endswith("ms") and ms[:-2].isdigit()):
        raise ValueError(f"bad response time {ms!r}")
    return LogRecord(ts, level, service, int(ms[:-2]), message.rstrip())
 
 
def parse_log(lines, on_bad=None):
    """Generator: yields one LogRecord at a time; malformed lines are reported and skipped."""
    for line_no, line in enumerate(lines, start=1):
        try:
            record = parse_line(line)
        except ValueError as e:
            if on_bad:
                on_bad(line_no, line.rstrip("\n"), str(e))
            continue                                                    # the pipeline keeps going
        yield record
 
 
def read_log(path, on_bad=None):
    with open(path, encoding="utf-8") as f:                             # file stays open only while iterating
        yield from parse_log(f, on_bad)
 
 
def heading(t):
    print(f"\n=== {t} ===")
 
 
def best_time(fn, *args, repeat=3):
    best = float("inf")
    for _ in range(repeat):
        t0 = time.perf_counter()
        result = fn(*args)
        best = min(best, time.perf_counter() - t0)
    return best, result
 
 
def peak_memory_mb(fn, *args):
    tracemalloc.start()
    fn(*args)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return peak / 1e6
 
 
# ---------- Task 5: the two versions ----------
def analytics_comprehension(path):
    with open(path, encoding="utf-8") as f:
        records = [r for r in parse_log(f)]                              # everything held in memory
    errors = [r for r in records if r.level == "ERROR"]
    services = sorted({r.service for r in records})
    avg = {s: sum(r.ms for r in records if r.service == s) / sum(1 for r in records if r.service == s)
           for s in services}                                           # one pass per service
    err_per_service = {s: sum(1 for r in errors if r.service == s) for s in services}
    return len(records), len(errors), err_per_service, avg
 
 
def analytics_loop(path):
    total = errors = 0
    sums, counts, err_counts = defaultdict(int), defaultdict(int), defaultdict(int)
    with open(path, encoding="utf-8") as f:
        for r in parse_log(f):                                           # one streaming pass
            total += 1
            sums[r.service] += r.ms
            counts[r.service] += 1
            if r.level == "ERROR":
                errors += 1
                err_counts[r.service] += 1
    services = sorted(counts)
    return (total, errors, {s: err_counts[s] for s in services},
            {s: sums[s] / counts[s] for s in services})
 
 
if __name__ == "__main__":
    P1, P2 = "sample_server_1.log", "sample_server_2.log"
 
    heading("Task 1: lazy generator and malformed lines")
    pulled = 0
    def counting(lines):
        global pulled
        for line in lines:
            pulled += 1
            yield line
    bad_demo = []
    gen = parse_log(counting(open(P1, encoding="utf-8")), on_bad=lambda n, l, why: bad_demo.append((n, l, why)))
    print("generator created, lines read so far:", pulled)
    first3 = [next(gen) for _ in range(3)]
    print(f"after taking 3 records, lines read: {pulled} (the file is NOT read in full)")
    for r in first3:
        print("  ", r.ts, r.level, r.service, r.ms)
    rest = sum(1 for _ in gen)
    print(f"consumed the rest: {rest + 3} valid records from {pulled} lines")
    print(f"malformed lines skipped inside the pipeline: {len(bad_demo)}")
    for n, line, why in bad_demo[:6]:
        print(f"  line {n:>3}: {line[:48]!r:<52} -> {why}")
 
    heading("Task 2: chain, groupby, islice")
    bad1, bad2 = [], []
    combined = chain(read_log(P1, lambda *a: bad1.append(a)), read_log(P2, lambda *a: bad2.append(a)))
    records = sorted(combined, key=lambda r: r.ts)                        # groupby needs sorted data
    print(f"chain joined 2 files: {len(records)} valid records, {len(bad1) + len(bad2)} malformed lines skipped")
    hour_key = lambda r: r.ts.strftime("%Y-%m-%d %H:00")
    errors = [r for r in records if r.level == "ERROR"]
    per_hour = {hour: sum(1 for _ in grp) for hour, grp in groupby(errors, key=hour_key)}
    print(f"errors per hour ({len(errors)} errors, {len(per_hour)} hours with errors):")
    for hour, n in list(per_hour.items())[:12]:
        print(f"  {hour}  {'#' * n} {n}")
    print("  ...")
    busiest = max(per_hour, key=per_hour.get)
    print("busiest hour:", busiest, "with", per_hour[busiest], "errors")
    first10 = list(islice((r for r in records if r.level == "ERROR"), 10))
    print("first 10 errors (islice stops the scan after 10):")
    for r in first10:
        print(f"  {r.ts:%m-%d %H:%M:%S}  {r.service:<12}{r.ms:>5}ms  {r.message}")
    shuffled = errors[:]
    random.Random(7).shuffle(shuffled)
    wrong = [hour for hour, _ in groupby(shuffled, key=hour_key)]
    print(f"groupby on UNSORTED data: {len(wrong)} groups instead of {len(per_hour)} -> the same hour appears many times")
 
    heading("Task 3: defaultdict(list) and dictionary comprehension")
    errors_by_service = defaultdict(list)
    times_by_service = defaultdict(list)
    for r in records:
        times_by_service[r.service].append(r.ms)
        if r.level == "ERROR":
            errors_by_service[r.service].append(r)
    avg_error_ms = {s: round(sum(r.ms for r in errs) / len(errs), 1) for s, errs in errors_by_service.items()}
    avg_all_ms = {s: round(sum(t) / len(t), 1) for s, t in times_by_service.items()}
    print(f"{'Service':<14}{'Errors':>7}{'Avg ms (errors)':>17}{'Avg ms (all requests)':>23}")
    for s in sorted(times_by_service):
        print(f"{s:<14}{len(errors_by_service[s]):>7}{avg_error_ms.get(s, 0):>17}{avg_all_ms[s]:>23}")
 
    heading("Task 4: functools.reduce versus built-in max")
    values = [r.ms for r in records]
    by_reduce = reduce(lambda a, b: a if a >= b else b, values)
    by_max = max(values)
    print(f"reduce: {by_reduce}  max: {by_max}  equal: {by_reduce == by_max}")
    slowest_reduce = reduce(lambda a, b: a if a.ms >= b.ms else b, records)
    slowest_max = max(records, key=lambda r: r.ms)
    print("slowest record by reduce:", slowest_reduce.service, slowest_reduce.ms, "ms |",
          "same record as max(key=):", slowest_reduce is slowest_max)
    try:
        reduce(lambda a, b: max(a, b), [])
    except TypeError as e:
        print("reduce on empty list without initial value -> TypeError:", e)
    try:
        max([])
    except ValueError as e:
        print("max on empty list -> ValueError:", e)
    print("with a default: reduce(..., [], 0) =", reduce(lambda a, b: max(a, b), [], 0), "| max([], default=0) =", max([], default=0))
 
    heading("Task 5: comprehension version versus explicit loop on 100,000 lines")
    BIG = "big_server.log"
    write_log(BIG, 100_000, datetime(2026, 11, 1), seed=100, step=(1, 3), bad_rate=0.02)
    print("generated", BIG, f"({os.path.getsize(BIG) / 1e6:.1f} MB, 100,000 lines, about 2% malformed)")
    t_a, res_a = best_time(analytics_comprehension, BIG)
    t_b, res_b = best_time(analytics_loop, BIG)
    m_a, m_b = peak_memory_mb(analytics_comprehension, BIG), peak_memory_mb(analytics_loop, BIG)
    print("identical results:", res_a == res_b)
    print(f"valid records: {res_a[0]:,}  errors: {res_a[1]:,}")
    print(f"{'Version':<28}{'Time (s)':>10}{'Peak memory (KB)':>20}")
    print(f"{'comprehensions (list)':<28}{t_a:>10.3f}{m_a * 1000:>20,.0f}")
    print(f"{'explicit loop (streaming)':<28}{t_b:>10.3f}{m_b * 1000:>20,.0f}")
    print(f"the comprehension version is {t_a / t_b:.1f}x slower and uses {m_a / m_b:,.0f}x more peak memory")
 
    big_values = [r.ms for r in parse_log(open(BIG, encoding="utf-8"))]
    t_red, _ = best_time(lambda: reduce(lambda a, b: a if a >= b else b, big_values))
    t_redmax, _ = best_time(lambda: reduce(max, big_values))
    t_max, _ = best_time(lambda: max(big_values))
    print(f"\nTask 4 timing on {len(big_values):,} response times:")
    print(f"  reduce(lambda)   {t_red * 1000:8.2f} ms")
    print(f"  reduce(max)      {t_redmax * 1000:8.2f} ms")
    print(f"  built-in max()   {t_max * 1000:8.2f} ms   ({t_red / t_max:.0f}x faster than reduce(lambda))")
 
    json.dump({"t_a": t_a, "t_b": t_b, "m_a": m_a, "m_b": m_b, "t_red": t_red, "t_redmax": t_redmax, "t_max": t_max,
               "valid": res_a[0], "errors": res_a[1], "bad": 100_000 - res_a[0]}, open("bench.json", "w"))
    os.remove(BIG)
