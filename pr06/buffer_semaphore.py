#!/usr/bin/env python3
"""Bounded ring buffer using empty/full semaphores and a mutex."""
from collections import Counter
import threading

CAPACITY, N_ITEMS, N_PRODUCERS, N_CONSUMERS = 5, 1000, 3, 2
STOP = object()
buffer = [None] * CAPACITY
head = tail = count = max_count = 0
mutex = threading.Lock()
empty = threading.Semaphore(CAPACITY)
full = threading.Semaphore(0)
consumed = []
errors = []
out_lock = threading.Lock()

def put(item):
    global tail, count, max_count
    empty.acquire()
    with mutex:
        if count >= CAPACITY:
            errors.append(f"overflow before put({item})")
        buffer[tail] = item
        tail = (tail + 1) % CAPACITY
        count += 1
        max_count = max(max_count, count)
    full.release()

def get():
    global head, count
    full.acquire()
    with mutex:
        item = buffer[head]
        buffer[head] = None
        head = (head + 1) % CAPACITY
        count -= 1
    empty.release()
    return item

def producer(pid):
    for item in range(pid, N_ITEMS, N_PRODUCERS):
        put(item)

def consumer():
    while True:
        item = get()
        if item is STOP:
            return
        with out_lock:
            consumed.append(item)

producers = [threading.Thread(target=producer, args=(p,)) for p in range(N_PRODUCERS)]
consumers = [threading.Thread(target=consumer) for _ in range(N_CONSUMERS)]
for t in consumers + producers: t.start()
for t in producers: t.join()
for _ in consumers: put(STOP)
for t in consumers: t.join()
counts = Counter(consumed)
assert len(consumed) == N_ITEMS and all(counts[i] == 1 for i in range(N_ITEMS))
assert not errors and max_count <= CAPACITY and count == 0
print(f"semaphore: consumed={len(consumed)}, unique={len(counts)}, duplicates={sum(v-1 for v in counts.values())}, missing={N_ITEMS-len(counts)}, max_buffer={max_count}/{CAPACITY}, overflow={len(errors)}")
print("all invariants: PASS")
