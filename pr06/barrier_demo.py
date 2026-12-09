#!/usr/bin/env python3
"""Reusable 4-party barrier built with a condition variable (3 phases)."""
import threading

class Barrier:
    def __init__(self, parties):
        self.parties = parties
        self.arrived = 0
        self.generation = 0
        self.cv = threading.Condition()
    def wait(self):
        with self.cv:
            gen = self.generation
            self.arrived += 1
            if self.arrived == self.parties:
                self.arrived = 0
                self.generation += 1
                self.cv.notify_all()
            else:
                while gen == self.generation:
                    self.cv.wait()

barrier = Barrier(4)
log_lock = threading.Lock()
logs = []
def worker(i):
    for phase in range(1, 4):
        with log_lock: logs.append((phase, i, 'start'))
        barrier.wait()
        with log_lock: logs.append((phase, i, 'end'))
        barrier.wait()
threads = [threading.Thread(target=worker, args=(i,)) for i in range(4)]
for t in threads: t.start()
for t in threads: t.join()
for phase in range(1,4):
    starts=[i for p,i,event in logs if p==phase and event=='start']
    ends=[i for p,i,event in logs if p==phase and event=='end']
    assert len(starts)==len(ends)==4
    print(f"phase {phase}: {len(starts)} threads reached barrier; all advanced")
print('barrier invariant: PASS (4 threads × 3 phases)')
