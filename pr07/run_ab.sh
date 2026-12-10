#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
python3 pipe_demo.py
python3 pipeline.py
# FIFO blocking handshake and cleanup
rm -f /tmp/chan
mkfifo /tmp/chan
(timeout 1 cat /tmp/chan > /tmp/pr07_fifo_out) & reader=$!
sleep 0.1
echo hello > /tmp/chan
wait "$reader" || true
cat /tmp/pr07_fifo_out
rm -f /tmp/chan /tmp/pr07_fifo_out
# FIFO calculator server/client
python3 fifo_server.py >/tmp/pr07_fifo_server.log 2>&1 & server=$!
for i in $(seq 1 50); do [ -p /tmp/pr07_fifo_requests ] && break; sleep .05; done
python3 fifo_client.py '21 * 2'
python3 fifo_client.py '5 + 7'
kill -TERM "$server"
wait "$server" || true
# Unix socket concurrent calculator clients
python3 unix_server.py >/tmp/pr07_unix_server.log 2>&1 & server=$!
for i in $(seq 1 50); do [ -S /tmp/pr07_calc.sock ] && break; sleep .05; done
python3 unix_client.py '21 * 2' & c1=$!
python3 unix_client.py '5 + 7' & c2=$!
wait $c1; wait $c2
kill -TERM "$server"
wait "$server" || true
[ ! -e /tmp/chan ] && [ ! -e /tmp/pr07_fifo_requests ] && [ ! -e /tmp/pr07_calc.sock ]
echo 'IPC cleanup: PASS'
