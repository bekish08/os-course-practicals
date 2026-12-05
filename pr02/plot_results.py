#!/usr/bin/env python3
"""Plot benchmark.csv to results/buffer_comparison.png (matplotlib required)."""
import csv
from pathlib import Path
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
with (ROOT / "results" / "benchmark.csv").open(newline="", encoding="utf-8") as stream:
    rows = list(csv.DictReader(stream))
fig, ax = plt.subplots(figsize=(8, 5), layout="constrained")
for mode, label, marker in (("readwrite", "read/write", "o"), ("stdio", "fread/fwrite", "s")):
    subset = [row for row in rows if row["mode"] == mode]
    x = [int(row["buffer_bytes"]) for row in subset]
    y = [float(row["median_sec"]) for row in subset]
    ax.plot(x, y, marker=marker, linewidth=2, label=label)
ax.set_xscale("log", base=2)
ax.set_yscale("log")
ax.set_xticks([1, 64, 4096, 65536], labels=["1", "64", "4096", "65536"])
ax.set_xlabel("Buffer size (bytes)")
ax.set_ylabel("Median copy time (seconds, log scale)")
ax.set_title("100 MiB file copy: system calls vs stdio")
ax.grid(True, which="both", linestyle=":", alpha=0.6)
ax.legend()
out = ROOT / "results" / "buffer_comparison.png"
fig.savefig(out, dpi=160)
print(out)
