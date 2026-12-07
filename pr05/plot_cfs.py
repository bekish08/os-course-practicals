#!/usr/bin/env python3
import csv
from pathlib import Path
import matplotlib.pyplot as plt

root = Path(__file__).resolve().parent
with (root / "results" / "cfs_nice.csv").open(newline="", encoding="utf-8") as stream:
    rows = list(csv.DictReader(stream))
nice = [int(row["nice"]) for row in rows]
expected = [float(row["expected_share_pct"]) for row in rows]
measured = [float(row["measured_share_pct"]) for row in rows]
x = list(range(len(nice)))
width = 0.38
fig, ax = plt.subplots(figsize=(7, 4))
ax.bar([i - width / 2 for i in x], expected, width, label="Expected from weights")
ax.bar([i + width / 2 for i in x], measured, width, label="Measured schedstat")
ax.set_xticks(x, [str(value) for value in nice])
ax.set_xlabel("nice value")
ax.set_ylabel("CPU share (%)")
ax.set_title("Fair scheduler CPU share on one CPU")
ax.grid(axis="y", alpha=.25)
ax.legend()
fig.tight_layout()
fig.savefig(root / "results" / "cfs_nice.png", dpi=160)
