#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <pthread.h>
#include <sched.h>
#include <semaphore.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#define N 5
enum mode { NAIVE, ORDERED, TRY_ROLLBACK, WAITER };
static pthread_mutex_t forks[N];
static pthread_barrier_t all_hold_left;
static pthread_barrier_t retry_hold_barrier, retry_attempt_barrier, retry_release_barrier;
static sem_t room;
static atomic_int stop_flag=0;
static long meals[N], retries[N];
static atomic_long max_wait_ns=0;
static enum mode strategy;
static double deadline;

static double now_sec(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec+t.tv_nsec/1e9;}
static long now_ns(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec*1000000000L+t.tv_nsec;}
static void record_wait(long ns){long old=atomic_load(&max_wait_ns);while(ns>old&&!atomic_compare_exchange_weak(&max_wait_ns,&old,ns)){} }
static int timed_second(int fork_id){
    while(!atomic_load(&stop_flag)){
        struct timespec until;clock_gettime(CLOCK_REALTIME,&until);until.tv_nsec+=10000000L;if(until.tv_nsec>=1000000000L){until.tv_sec++;until.tv_nsec-=1000000000L;}
        int rc=pthread_mutex_timedlock(&forks[fork_id],&until);
        if(rc==0){
            if(atomic_load(&stop_flag)){pthread_mutex_unlock(&forks[fork_id]);return ETIMEDOUT;}
            return 0;
        }
        if(rc!=ETIMEDOUT) return rc;
    }
    return ETIMEDOUT;
}
static void *philosopher(void *arg){
    int id=(int)(long)arg,left=id,right=(id+1)%N;
    while(!atomic_load(&stop_flag)&&now_sec()<deadline){
        long begin=now_ns();int first=left,second=right;
        if(strategy==ORDERED&&first>second){int t=first;first=second;second=t;}
        if(strategy==WAITER)sem_wait(&room);
        pthread_mutex_lock(&forks[first]);
        if(strategy==NAIVE){
            pthread_barrier_wait(&all_hold_left);
            if(timed_second(second)==0){meals[id]++;pthread_mutex_unlock(&forks[second]);}
            else {record_wait(now_ns()-begin);pthread_mutex_unlock(&forks[first]);break;}
        }else if(strategy==TRY_ROLLBACK){
            /* Barrier deliberately synchronizes retries to make livelock reproducible. */
            pthread_barrier_wait(&retry_hold_barrier);
            if(pthread_mutex_trylock(&forks[second])==0){
                record_wait(now_ns()-begin);meals[id]++;pthread_mutex_unlock(&forks[second]);
            }else{
                retries[id]++;record_wait(now_ns()-begin);
            }
            pthread_barrier_wait(&retry_attempt_barrier);
            pthread_mutex_unlock(&forks[first]);
            pthread_barrier_wait(&retry_release_barrier);
            continue;
        }else{
            pthread_mutex_lock(&forks[second]);record_wait(now_ns()-begin);meals[id]++;
            pthread_mutex_unlock(&forks[second]);
        }
        pthread_mutex_unlock(&forks[first]);
        if(strategy==WAITER)sem_post(&room);
        sched_yield();
    }
    return NULL;
}
static enum mode parse(const char*s){if(!strcmp(s,"naive"))return NAIVE;if(!strcmp(s,"ordered"))return ORDERED;if(!strcmp(s,"trylock"))return TRY_ROLLBACK;if(!strcmp(s,"waiter"))return WAITER;fprintf(stderr,"mode: naive|ordered|trylock|waiter\n");exit(2);}
int main(int argc,char**argv){
    const char *name=argc>1?argv[1]:"ordered";
    strategy=parse(name);double seconds=argc>2?atof(argv[2]):10.0;if(seconds<=0)return 2;
    for(int i=0;i<N;i++)pthread_mutex_init(&forks[i],NULL);
    pthread_barrier_init(&all_hold_left,NULL,N);pthread_barrier_init(&retry_hold_barrier,NULL,N);pthread_barrier_init(&retry_attempt_barrier,NULL,N);pthread_barrier_init(&retry_release_barrier,NULL,N);sem_init(&room,0,N-1);
    pthread_t threads[N];deadline=now_sec()+seconds;
    for(int i=0;i<N;i++)pthread_create(&threads[i],NULL,philosopher,(void*)(long)i);
    struct timespec d={0,20000000};while(now_sec()<deadline)nanosleep(&d,NULL);
    atomic_store(&stop_flag,1);
    for(int i=0;i<N;i++)pthread_join(threads[i],NULL);
    long min=meals[0],max=meals[0];for(int i=1;i<N;i++){if(meals[i]<min)min=meals[i];if(meals[i]>max)max=meals[i];}
    printf("variant=%s duration=%.1f s meals(min/max)=%ld/%ld max_wait=%.6f s per_philosopher=",name,seconds,min,max,atomic_load(&max_wait_ns)/1e9);
    for(int i=0;i<N;i++)printf("%s%ld",i?",":"",meals[i]);
    if(strategy==TRY_ROLLBACK){long total=0;for(int i=0;i<N;i++)total+=retries[i];printf(" retries=%ld",total);}
    puts("");
    for(int i=0;i<N;i++) pthread_mutex_destroy(&forks[i]);
    pthread_barrier_destroy(&all_hold_left);pthread_barrier_destroy(&retry_hold_barrier);pthread_barrier_destroy(&retry_attempt_barrier);pthread_barrier_destroy(&retry_release_barrier);sem_destroy(&room);return 0;
}
