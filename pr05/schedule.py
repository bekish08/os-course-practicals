"""Сравнение FCFS, SJF и Round Robin для набора из лекции."""
from collections import deque
JOBS = [("P1",0,8),("P2",1,4),("P3",2,9),("P4",3,5)]

def metrics(completion):
    rows=[]
    for name, arrival, burst in JOBS:
        turnaround=completion[name]-arrival
        rows.append((name, completion[name], turnaround-burst, turnaround))
    return rows

def fcfs():
    t=0; done={}
    for n,a,b in sorted(JOBS,key=lambda x:x[1]): t=max(t,a)+b; done[n]=t
    return done

def sjf():
    t=0; remaining=JOBS[:]; done={}
    while remaining:
        ready=[j for j in remaining if j[1]<=t]
        if not ready: t=min(j[1] for j in remaining); continue
        job=min(ready,key=lambda x:x[2]); t+=job[2]; done[job[0]]=t; remaining.remove(job)
    return done

def rr(q=3):
    pending=sorted(JOBS,key=lambda x:x[1]); ready=deque(); rem={n:b for n,a,b in JOBS}; done={}; t=0
    while pending or ready:
        while pending and pending[0][1]<=t: ready.append(pending.pop(0))
        if not ready: t=pending[0][1]; continue
        n,a,b=ready.popleft(); run=min(q,rem[n]); t+=run; rem[n]-=run
        while pending and pending[0][1]<=t: ready.append(pending.pop(0))
        if rem[n]: ready.append((n,a,b))
        else: done[n]=t
    return done

def show(label, done):
    rows=metrics(done)
    print(f"\n{label}: процесс | завершение | ожидание | оборот")
    for row in rows: print(" | ".join(map(str,row)))
    print(f"Среднее ожидание: {sum(r[2] for r in rows)/len(rows):.2f}; средний оборот: {sum(r[3] for r in rows)/len(rows):.2f}")
if __name__ == "__main__":
    show("FCFS",fcfs()); show("SJF (непрерываемый)",sjf()); show("Round Robin, квант=3",rr())
