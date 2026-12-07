#!/usr/bin/env python3
import csv
from pathlib import Path
import matplotlib.pyplot as plt

root = Path(__file__).resolve().parent
with (root / "results" / "scaling.csv").open(newline="", encoding="utf-8") as stream:
    rows = list(csv.DictReader(stream))
n = [int(row["threads"]) for row in rows]
t = [float(row["median_sec"]) for row in rows]
speedup = [float(row["speedup"]) for row in rows]
fig, axes = plt.subplots(1, 2, figsize=(10, 4))
axes[0].plot(n, t, "o-", label="Measured")
axes[0].set(xlabel="pthread count", ylabel="Median time (s)", title="Sum of 10⁸ integers")
axes[0].grid(True, alpha=.3)
axes[1].plot(n, speedup, "o-", label="Measured")
axes[1].plot(n, n, "--", label="Ideal")
axes[1].set(xlabel="pthread count", ylabel="Speedup", title="Parallel speedup")
axes[1].legend(); axes[1].grid(True, alpha=.3)
fig.tight_layout()
fig.savefig(root / "results" / "pthread_scaling.png", dpi=160)
