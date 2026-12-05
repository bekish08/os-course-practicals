#!/usr/bin/env bash
set -euo pipefail
strategy="${1:-first}"
for scenario in small mixed large; do
  ./allocator_bench --allocator my --strategy "$strategy" --scenario "$scenario"
  ./allocator_bench --allocator libc --strategy "$strategy" --scenario "$scenario"
done
