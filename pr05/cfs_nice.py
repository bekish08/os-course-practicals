#!/usr/bin/env python3
"""Measure Linux fair-scheduler CPU time for different nice values on one CPU."""
import csv
import multiprocessing as mp
import os
import time
from pathlib import Path

NICE_VALUES = (0, 5, 10, 15)
WEIGHTS = {0: 1024, 5: 335, 10: 110, 15: 36}
DURATION = 6.0
ROOT = Path(__file__).resolve().parent


def worker(nice, cpu, ready, start, release):
    os.sched_setaffinity(0, {cpu})
    os.nice(nice)
    ready.set()
    start.wait()
    until = time.monotonic() + DURATION
    value = 1
    while time.monotonic() < until:
        value = (value * 1664525 + 1013904223) & 0xFFFFFFFF
    release.wait()
    return value


def runtime_ns(pid):
    return int(Path(f"/proc/{pid}/schedstat").read_text().split()[0])


def main():
    cpus = os.sched_getaffinity(0)
    cpu = min(cpus)
    ctx = mp.get_context("fork")
    start, release = ctx.Event(), ctx.Event()
    ready = [ctx.Event() for _ in NICE_VALUES]
    procs = []
    for nice, event in zip(NICE_VALUES, ready):
        p = ctx.Process(target=worker, args=(nice, cpu, event, start, release))
        p.start(); procs.append(p)
    for event in ready:
        if not event.wait(10):
            raise RuntimeError("worker did not become ready")
    before = {p.pid: runtime_ns(p.pid) for p in procs}
    start.set()
    time.sleep(DURATION + 0.2)
    after = {p.pid: runtime_ns(p.pid) for p in procs}
    release.set()
    for p in procs:
        p.join()
        if p.exitcode:
            raise RuntimeError(f"worker {p.pid} exited with {p.exitcode}")
    deltas = [after[p.pid] - before[p.pid] for p in procs]
    total = sum(deltas)
    total_weight = sum(WEIGHTS.values())
    rows = []
    for nice, p, delta in zip(NICE_VALUES, procs, deltas):
        rows.append({"pid": p.pid, "nice": nice, "weight": WEIGHTS[nice],
                     "expected_share_pct": f"{WEIGHTS[nice] / total_weight * 100:.2f}",
                     "schedstat_runtime_ms": f"{delta / 1e6:.2f}",
                     "measured_share_pct": f"{delta / total * 100:.2f}"})
    output = ROOT / "results" / "cfs_nice.csv"
    output.parent.mkdir(exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader(); writer.writerows(rows)
    print(f"kernel={os.uname().release} cpu={cpu} duration={DURATION:.1f}s; schedstat is per-PID run time")
    print("nice weight expected% measured% runtime_ms")
    for row in rows:
        print(f"{row['nice']:>4} {row['weight']:>6} {row['expected_share_pct']:>9} "
              f"{row['measured_share_pct']:>9} {row['schedstat_runtime_ms']:>10}")
    print(f"saved {output}")


if __name__ == "__main__":
    main()
