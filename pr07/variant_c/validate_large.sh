#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
ONE_GB=$((1024*1024*1024))
for method in pipe posix_mq shm unix_socket; do ./ipc_bench "$method" 1048576 "$ONE_GB"; done
strace -c ./ipc_bench pipe 4096 $((16*1024*1024)) 2>&1 | tail -18
perf stat -e cycles,instructions ./ipc_bench pipe 4096 $((16*1024*1024)) 2>&1 | tail -12 || true
# SIGTERM cleanup for shared-memory and message-queue objects
for method in shm posix_mq; do
  ./ipc_bench "$method" 64 "$ONE_GB" >/tmp/pr07_term.log 2>&1 & pid=$!
  sleep .1
  kill -TERM "$pid"
  wait "$pid" || true
done
rm -f /tmp/pr07_term.log
if ls /dev/shm /dev/mqueue 2>/dev/null | grep -E 'pr07_(shm|[0-9])'; then exit 1; fi
echo 'SIGTERM cleanup: no pr07 shared-memory or mq names remain'
