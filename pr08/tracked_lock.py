#!/usr/bin/env python3
"""Lock wrapper that detects a wait-for cycle before blocking the caller."""
import threading

class DeadlockDetected(RuntimeError): pass

class TrackedLock:
    _guard=threading.Lock()
    _waiting={}
    def __init__(self,name,on_wait=None):
        self.name=name; self._lock=threading.Lock(); self.owner=None; self.on_wait=on_wait
    @classmethod
    def _path(cls,start,target):
        path=[]; node=start; seen=set()
        while node is not None and node not in seen:
            path.append(node)
            if node==target: return path
            seen.add(node); node=cls._waiting.get(node)
        return None
    def acquire(self):
        current=threading.current_thread().name
        with self._guard:
            if self.owner is None:
                self._lock.acquire(); self.owner=current
                return True
            owner=self.owner
            self._waiting[current]=owner
            path=self._path(owner,current)
            if path:
                del self._waiting[current]
                raise DeadlockDetected('wait-for cycle: '+' -> '.join([current]+path))
        if self.on_wait: self.on_wait(current,self.name)
        self._lock.acquire()
        with self._guard:
            self.owner=current; self._waiting.pop(current,None)
        return True
    def release(self):
        current=threading.current_thread().name
        with self._guard:
            if self.owner!=current: raise RuntimeError('lock released by non-owner')
            self.owner=None; self._lock.release()
    def __enter__(self): self.acquire(); return self
    def __exit__(self,*_): self.release()
