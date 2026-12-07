#!/usr/bin/env python3
"""Collect repeated pthread scaling and microbenchmark results."""
import csv
import re
import statistics
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BIN = ROOT / "threads_bench"
OUT = ROOT / "results"
COUNTS = (1, 2, 4, 8, 16)
RUNS = 5


def timed(command, pattern):
    text = subprocess.run(command, cwd=ROOT, check=True, text=True, capture_output=True).stdout.strip()
    print(text)
    match = re.search(pattern, text)
    if not match:
        raise RuntimeError(f"could not parse output: {text}")
    return float(match.group(1))


def main():
    OUT.mkdir(exist_ok=True)
    rows = []
    baseline = None
    for count in COUNTS:
        times = [timed([str(BIN), "scale", str(count)], r"elapsed_sec=([0-9.]+)") for _ in range(RUNS)]
        median = statistics.median(times)
        if count == 1:
            baseline = median
        rows.append({"threads": count, "median_sec": f"{median:.9f}",
                     "speedup": f"{baseline / median:.3f}",
                     "runs_sec": ";".join(f"{value:.9f}" for value in times)})
        print(f"MEDIAN N={count}: {median:.9f} s; speedup={baseline / median:.3f}x")
    with (OUT / "scaling.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=("threads", "median_sec", "speedup", "runs_sec"))
        writer.writeheader(); writer.writerows(rows)
    overhead = [timed([str(BIN), "creation"], r"pthread_create_join_sec=([0-9.]+)") for _ in range(3)]
    forks = []
    for _ in range(3):
        text = subprocess.run([str(BIN), "creation"], cwd=ROOT, check=True, text=True, capture_output=True).stdout.strip()
        print(text)
        forks.append(float(re.search(r"fork_wait_sec=([0-9.]+)", text).group(1)))
    false_results = [subprocess.run([str(BIN), "false-sharing", "4"], cwd=ROOT, check=True,
                                    text=True, capture_output=True).stdout.strip() for _ in range(5)]
    (OUT / "microbench.txt").write_text(
        "pthread_create/join vs fork/wait (10,000 iterations; 3 runs each)\n" +
        f"pthread median seconds: {statistics.median(overhead):.6f}\n" +
        f"fork median seconds: {statistics.median(forks):.6f}\n\n" +
        "False sharing (4 threads, 1,000,000 increments each; adjacent vs 64-byte padded)\n" +
        "\n".join(false_results) + "\n", encoding="utf-8")
    print((OUT / "microbench.txt").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
