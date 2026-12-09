#!/usr/bin/env bash
set -e
cd /mnt/c/Users/User/Documents/Codex/2026-12-04/new-chat/work/os-pr06-sync-classroom/variant_c
make clean all
for n in 2 4 16; do
  ./lock_bench short spin "$n"
  ./lock_bench short mutex "$n"
done
for n in 2 4 16; do
  ./lock_bench long spin "$n"
  ./lock_bench long mutex "$n"
done
./rw_starvation reader-priority
./rw_starvation fair
gcc -std=c11 -O1 -g -Wall -Wextra -pthread -fsanitize=thread lock_bench.c -o lock_bench_tsan
./lock_bench_tsan short spin 4
