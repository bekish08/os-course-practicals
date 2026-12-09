#!/usr/bin/env python3
"""Demonstrate why a condition predicate must be checked in a while loop."""
import threading

cv = threading.Condition()
ready = False
waiting = threading.Event()

def broken_waiter():
    global ready
    with cv:
        if not ready:                 # deliberately wrong: one wake is assumed to mean ready
            waiting.set()
            cv.wait(timeout=2)
        if not ready:
            print('BROKEN: woke while predicate is false; consumer would read an empty buffer')

t = threading.Thread(target=broken_waiter)
t.start()
waiting.wait()
with cv:
    ready = True                      # producer publishes an item and wakes the waiters
    cv.notify()
    ready = False                     # another consumer takes it before waiter reacquires cv
t.join()

print('Correct pattern: while not ready: cv.wait() — recheck predicate after every wake')
