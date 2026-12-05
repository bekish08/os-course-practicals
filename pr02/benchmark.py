#!/usr/bin/env python3
"""Run three copy trials per mode/buffer and save medians in results/benchmark.csv."""
import csv
import re
import statistics
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EXE = ROOT / "copybench"
RESULTS = ROOT / "results"
SIZES = (1, 64, 4096, 65536)
REPEATS = 3

def main():
    RESULTS.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="pr02-copy-") as temp_name:
        temp = Path(temp_name)
        src, dst = temp / "big.bin", temp / "out.bin"
        with src.open("wb") as output:
            subprocess.run(["head", "-c", "100M", "/dev/urandom"], stdout=output, check=True)
        rows = []
        for mode in ("readwrite", "stdio"):
            for size in SIZES:
                times = []
                for run in range(1, REPEATS + 1):
                    result = subprocess.run([str(EXE), mode, str(size), str(src), str(dst)],
                                            text=True, capture_output=True, check=True)
                    print(f"{mode} buffer={size} run={run}: {result.stdout.strip()}")
                    subprocess.run(["cmp", "-s", str(src), str(dst)], check=True)
                    match = re.search(r"elapsed_sec=([0-9.]+)", result.stdout)
                    if not match:
                        raise RuntimeError(f"missing elapsed time: {result.stdout}")
                    times.append(float(match.group(1)))
                median = statistics.median(times)
                rows.append({"mode": mode, "buffer_bytes": size, "median_sec": f"{median:.6f}",
                             "runs_sec": ";".join(f"{value:.6f}" for value in times)})
                print(f"MEDIAN {mode} buffer={size}: {median:.6f} s")
        with (RESULTS / "benchmark.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=("mode", "buffer_bytes", "median_sec", "runs_sec"))
            writer.writeheader(); writer.writerows(rows)
        print(f"Saved {RESULTS / 'benchmark.csv'}")

if __name__ == "__main__":
    main()
