"""Generates server logs: two small sample files and (on demand) a 100,000-line file."""
import random
from datetime import datetime, timedelta
 
SERVICES = {"auth-svc": (20, 180), "payment-svc": (80, 600), "search-svc": (30, 300), "orders-svc": (50, 400)}
LEVELS = ["INFO", "DEBUG", "WARN", "ERROR"]
WEIGHTS = [70, 10, 12, 8]
MESSAGES = {
    "INFO": ["request completed", "user logged in", "cache refreshed"],
    "DEBUG": ["query plan chosen", "retry scheduled"],
    "WARN": ["slow response detected", "connection pool at 80%"],
    "ERROR": ["database timeout", "payment gateway unreachable", "null reference in handler", "upstream returned 503"],
}
BAD_KINDS = ["blank", "short", "bad_time", "bad_ms", "bad_level"]
 
 
def make_line(rng, ts):
    level = rng.choices(LEVELS, WEIGHTS)[0]
    service = rng.choice(list(SERVICES))
    lo, hi = SERVICES[service]
    ms = rng.randint(lo, hi) * (3 if level == "ERROR" else 1)
    return level, service, ms, f"{ts:%Y-%m-%d %H:%M:%S} {level} {service} {ms}ms {rng.choice(MESSAGES[level])}"
 
 
def corrupt(rng, line):
    kind = rng.choice(BAD_KINDS)
    parts = line.split(" ", 5)
    if kind == "blank":
        return ""
    if kind == "short":
        return " ".join(parts[:3])
    if kind == "bad_time":
        return "2026-13-45 99:99:99 " + " ".join(parts[2:])
    if kind == "bad_ms":
        parts[4] = "12x4ms"
        return " ".join(parts)
    parts[2] = "FATAL"
    return " ".join(parts)
 
 
def write_log(path, n_lines, start, seed, step=(60, 900), bad_rate=0.04):
    rng = random.Random(seed)
    ts = start
    with open(path, "w", encoding="utf-8") as f:
        for _ in range(n_lines):
            ts += timedelta(seconds=rng.randint(*step))
            _, _, _, line = make_line(rng, ts)
            if rng.random() < bad_rate:
                line = corrupt(rng, line)
            f.write(line + "\n")
 
 
if __name__ == "__main__":
    write_log("sample_server_1.log", 150, datetime(2026, 11, 29, 6, 0, 0), seed=1)
    write_log("sample_server_2.log", 150, datetime(2026, 11, 29, 21, 0, 0), seed=2)
    print("wrote sample_server_1.log and sample_server_2.log")
