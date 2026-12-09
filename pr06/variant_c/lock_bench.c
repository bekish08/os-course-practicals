#define _POSIX_C_SOURCE 200809L
#include <pthread.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

typedef struct { int spin; int long_section; long iterations; } args_t;
static volatile unsigned char spin_flag = 0;
static pthread_mutex_t mutex = PTHREAD_MUTEX_INITIALIZER;
static uint64_t shared_value = 0;

static void spin_lock(void) {
    while (__atomic_test_and_set(&spin_flag, __ATOMIC_ACQUIRE)) { }
}
static void spin_unlock(void) { __atomic_clear(&spin_flag, __ATOMIC_RELEASE); }
static double now_sec(void) {
    struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t);
    return (double)t.tv_sec + (double)t.tv_nsec / 1e9;
}
static void *worker(void *p) {
    args_t *a = p;
    for (long i=0; i<a->iterations; ++i) {
        if (a->spin) spin_lock(); else pthread_mutex_lock(&mutex);
        if (a->long_section) {
            volatile uint64_t x = (uint64_t)i;
            for (int k=0; k<300; ++k) x = x * 1664525u + 1013904223u;
            (void)x;
            ++shared_value;
        } else {
            ++shared_value;
        }
        if (a->spin) spin_unlock(); else pthread_mutex_unlock(&mutex);
    }
    return NULL;
}
int main(int argc, char **argv) {
    if (argc != 4) { fprintf(stderr,"usage: %s short|long spin|mutex THREADS\n",argv[0]); return 2; }
    int is_long = argv[1][0]=='l', is_spin = argv[2][0]=='s';
    int n = atoi(argv[3]);
    if (n < 1 || n > 128) return 2;
    long iterations = is_long ? 5000 : 100000;
    pthread_t *threads = calloc((size_t)n, sizeof(*threads));
    args_t a = {is_spin,is_long,iterations};
    shared_value = 0; spin_flag = 0;
    double start = now_sec();
    for (int i=0;i<n;i++) if (pthread_create(&threads[i],NULL,worker,&a)!=0) return 3;
    for (int i=0;i<n;i++) pthread_join(threads[i],NULL);
    double elapsed = now_sec()-start;
    uint64_t expected = (uint64_t)n * (uint64_t)iterations;
    if (shared_value != expected) { fprintf(stderr,"counter invariant failed: %llu != %llu\n",(unsigned long long)shared_value,(unsigned long long)expected); return 1; }
    printf("threads=%d section=%s lock=%s time=%.6f s counter=%llu PASS\n",n,is_long?"long":"short",is_spin?"spinlock":"pthread_mutex",elapsed,(unsigned long long)shared_value);
    free(threads); pthread_mutex_destroy(&mutex); return 0;
}
