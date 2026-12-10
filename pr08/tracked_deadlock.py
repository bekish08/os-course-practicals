#!/usr/bin/env python3
"""Deterministically exercises TrackedLock with the same opposite lock order."""
import threading
from tracked_lock import TrackedLock, DeadlockDetected

waiting=threading.Event()
lock_a=TrackedLock('A')
lock_b=TrackedLock('B',on_wait=lambda _thread,_lock: waiting.set())

def worker_1():
    with lock_a:
        print('worker_1 owns A; requesting B')
        with lock_b: print('worker_1 entered both locks')

def worker_2():
    with lock_b:
        print('worker_2 owns B')
        waiting.wait()
        print('worker_2 requests A')
        try:
            with lock_a: print('worker_2 entered both locks')
        except DeadlockDetected as exc: print(type(exc).__name__+':',exc)

t2=threading.Thread(target=worker_2,name='worker_2');t2.start()
while lock_b.owner!='worker_2': pass
t1=threading.Thread(target=worker_1,name='worker_1');t1.start()
t1.join();t2.join()
print('TrackedLock exited without hanging')
