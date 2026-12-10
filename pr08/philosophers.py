#!/usr/bin/env python3
"""Three dining-philosopher solutions for variant B."""
import argparse, threading, time

N=5
def run(mode,target=100):
    forks=[threading.Lock() for _ in range(N)]
    room=threading.Semaphore(N-1)
    barrier=threading.Barrier(N) if mode=='naive' else None
    meals=[0]*N
    def philosopher(i):
        left,right=i,(i+1)%N
        if mode=='naive':
            forks[left].acquire(); barrier.wait(); forks[right].acquire()
            meals[i]+=1; forks[right].release(); forks[left].release(); return
        while meals[i]<target:
            if mode=='ordered':
                first,second=sorted((left,right))
                with forks[first]:
                    with forks[second]: meals[i]+=1
            elif mode=='waiter':
                with room:
                    with forks[left]:
                        with forks[right]: meals[i]+=1
            time.sleep(0)
    threads=[threading.Thread(target=philosopher,args=(i,),daemon=(mode=='naive')) for i in range(N)]
    for t in threads:t.start()
    if mode=='naive':
        for t in threads:t.join(.5)
        print('наивный: meals='+str(meals)+'; deadlock observed='+str(any(t.is_alive() for t in threads)))
    else:
        for t in threads:t.join()
        print(f'{mode}: meals='+str(meals)+'; all_reached_target='+str(all(x==target for x in meals)))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['naive','ordered','waiter']);a=p.parse_args();run(a.mode)
