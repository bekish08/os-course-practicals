#!/usr/bin/env bash
set -euo pipefail
make clean all
python3 translate.py refs.txt
./pagemap_probe
./mmap_shared
./page_walk page
./page_walk 64
if command -v perf >/dev/null 2>&1; then
  perf stat -e dTLB-load-misses ./page_walk page || echo "perf event unavailable in this environment"
  perf stat -e dTLB-load-misses ./page_walk 64 || echo "perf event unavailable in this environment"
else
  echo "perf is not installed; skip hardware-counter measurements"
fi
./madvise_demo
