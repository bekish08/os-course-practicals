#!/usr/bin/env python3
"""Compare sending 10^7 int64 values by multiprocessing.Pipe vs shared memory."""
from array import array
from multiprocessing import Pipe, Process, shared_memory
import time

def pipe_reader(conn):
    data=conn.recv_bytes()
    values=array('q'); values.frombytes(data)
    result=sum(values)
    conn.send(result)
    conn.close()

def shm_reader(name,size,conn):
    block=shared_memory.SharedMemory(name=name)
    conn.recv()                         # parent has finished copying the payload
    values=array('q'); values.frombytes(block.buf[:size])
    result=sum(values)
    conn.send(result); conn.close(); block.close()
def main():
    n=10_000_000
    payload=array('q',range(n)).tobytes()
    expected=n*(n-1)//2
    parent,child=Pipe(duplex=True)
    p=Process(target=pipe_reader,args=(child,)); p.start(); child.close()
    t=time.perf_counter(); parent.send_bytes(payload); pipe_sum=parent.recv(); pipe_seconds=time.perf_counter()-t
    p.join(); parent.close()
    assert p.exitcode==0 and pipe_sum==expected
    print(f'Pipe: values={n}, bytes={len(payload)}, sum_ok={pipe_sum==expected}, transfer+sum={pipe_seconds:.3f} s')

    shm=shared_memory.SharedMemory(create=True,size=len(payload))
    parent,child=Pipe(duplex=True)
    p=Process(target=shm_reader,args=(shm.name,len(payload),child)); p.start(); child.close()
    t=time.perf_counter(); shm.buf[:]=payload; parent.send('ready'); shm_sum=parent.recv(); shm_seconds=time.perf_counter()-t
    p.join(); parent.close()
    print(f'shared_memory: child_exit={p.exitcode}, expected_sum={expected}, actual_sum={shm_sum}')
    shm.close(); shm.unlink()
    assert p.exitcode==0 and shm_sum==expected
    print(f'shared_memory: values={n}, bytes={len(payload)}, sum_ok={shm_sum==expected}, copy+sum={shm_seconds:.3f} s')
    print('cleanup: shared memory unlinked')

if __name__=='__main__': main()
