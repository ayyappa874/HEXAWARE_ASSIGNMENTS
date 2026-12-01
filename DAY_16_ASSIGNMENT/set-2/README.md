# Day 16 – Set 2: Server Log Analytics

**Python 3.9+ | Standard library only**

An operations team analyses application logs to identify malformed entries, hourly error trends, service-level response times and memory/performance differences.

## Concepts covered
- Lazy generators and `NamedTuple`
- Parsing and handling malformed log lines
- `itertools.chain`, `groupby` and `islice`
- `defaultdict` and dictionary comprehensions
- `functools.reduce` compared with built-in `max`
- Streaming versus in-memory processing
- Runtime and peak-memory measurement with `time` and `tracemalloc`

## Files
- `log_analytics.py` – log parsing, analytics and benchmark.
- `gen_logs.py` – creates sample logs and the 100,000-line benchmark log.
- `sample_server_1.log`, `sample_server_2.log` – generated sample inputs.
- `execution_check.txt` – local run results.
- `Screenshots/` – add your own terminal screenshots.

## Run
```bash
python gen_logs.py
python log_analytics.py
```
