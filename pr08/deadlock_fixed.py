#!/usr/bin/env python3
"""Deadlock-free version: every worker acquires locks in the same global order."""
import threading

lock_a = threading.Lock()
lock_b = threading.Lock()

def worker(name):
    with lock_a:
        print(f'{name}: acquired lock_a')
        with lock_b:
            print(f'{name}: acquired lock_b; critical section complete')

threads = [threading.Thread(target=worker, args=(name,)) for name in ('worker_1','worker_2')]
for t in threads: t.start()
for t in threads: t.join()
print('completed without deadlock')
