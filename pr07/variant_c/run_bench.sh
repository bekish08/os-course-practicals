#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
make clean all
TOTAL=$((64*1024*1024))
for method in pipe posix_mq shm unix_socket; do
  for block in 64 4096 1048576; do
    ./ipc_bench "$method" "$block" "$TOTAL"
  done
done
ONE_GB=$((1024*1024*1024))
for method in pipe posix_mq shm unix_socket; do
  ./ipc_bench "$method" 1048576 "$ONE_GB"
done
