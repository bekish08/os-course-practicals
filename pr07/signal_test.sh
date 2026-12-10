#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
python3 pipe_demo.py
python3 pipeline.py
python3 -u signal_demo.py >/tmp/pr07_signal.log 2>&1 & pid=$!
sleep 1
kill -INT "$pid"
sleep 1.2
kill -INT "$pid"
sleep 1.2
kill -TERM "$pid"
wait "$pid" || true
cat /tmp/pr07_signal.log
rm -f /tmp/pr07_signal.log
