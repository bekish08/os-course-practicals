#define _GNU_SOURCE
#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <inttypes.h>
#include <pthread.h>
#include <sched.h>
#include <signal.h>
#include <stdalign.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
#include <stdatomic.h>

#define ELEMENTS UINT64_C(100000000)
#define REPEATS UINT64_C(1000000)
#define CREATE_ITERS 10000
#define MAX_THREADS 16
#define CLONE_STACK_BYTES (1024 * 1024)

typedef struct { uint64_t begin, end, sum; } SumTask;
typedef struct { volatile uint64_t value; } Counter;
typedef struct { alignas(64) volatile uint64_t value; unsigned char padding[56]; } PaddedCounter;
static uint64_t *values;

static double now_sec(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t) != 0) { perror("clock_gettime"); exit(1); }
    return (double)t.tv_sec + (double)t.tv_nsec / 1e9;
}

static void *sum_worker(void *arg) {
    SumTask *task = arg;
    uint64_t n = task->begin, total = 0;
    for (; n < task->end; ++n) total += values[n];
    task->sum = total;
    return NULL;
}

static void check_pthread(int rc, const char *what) {
    if (rc != 0) { fprintf(stderr, "%s: %s\n", what, strerror(rc)); exit(1); }
}

static int scale(int count) {
    pthread_t threads[MAX_THREADS];
    SumTask tasks[MAX_THREADS];
    if (count < 1 || count > MAX_THREADS) return 2;
    values = malloc((size_t)ELEMENTS * sizeof(*values));
    if (!values) { perror("malloc 100M-element array"); return 1; }
    for (uint64_t i = 0; i < ELEMENTS; ++i) values[i] = i;
    double start = now_sec();
    for (int i = 0; i < count; ++i) {
        tasks[i].begin = ELEMENTS * (uint64_t)i / (uint64_t)count;
        tasks[i].end = ELEMENTS * (uint64_t)(i + 1) / (uint64_t)count;
        tasks[i].sum = 0;
        check_pthread(pthread_create(&threads[i], NULL, sum_worker, &tasks[i]), "pthread_create");
    }
    uint64_t total = 0;
    for (int i = 0; i < count; ++i) { check_pthread(pthread_join(threads[i], NULL), "pthread_join"); total += tasks[i].sum; }
    double elapsed = now_sec() - start;
    free(values);
    values = NULL;
    if (total != UINT64_C(4999999950000000)) { fprintf(stderr, "wrong sum: %" PRIu64 "\n", total); return 1; }
    printf("threads=%d elements=%" PRIu64 " sum=%" PRIu64 " elapsed_sec=%.9f\n", count, ELEMENTS, total, elapsed);
    return 0;
}

static void *empty_worker(void *arg) { (void)arg; return NULL; }

static int creation_cost(void) {
    double start = now_sec();
    for (int i = 0; i < CREATE_ITERS; ++i) {
        pthread_t t; check_pthread(pthread_create(&t, NULL, empty_worker, NULL), "pthread_create");
        check_pthread(pthread_join(t, NULL), "pthread_join");
    }
    double thread_s = now_sec() - start;
    start = now_sec();
    for (int i = 0; i < CREATE_ITERS; ++i) {
        pid_t pid = fork();
        if (pid < 0) { perror("fork"); return 1; }
        if (pid == 0) _exit(0);
        int status;
        while (waitpid(pid, &status, 0) < 0) { if (errno != EINTR) { perror("waitpid"); return 1; } }
        if (!WIFEXITED(status) || WEXITSTATUS(status) != 0) return 1;
    }
    double fork_s = now_sec() - start;
    printf("iterations=%d pthread_create_join_sec=%.6f fork_wait_sec=%.6f\n", CREATE_ITERS, thread_s, fork_s);
    return 0;
}

static void *false_worker(void *arg) {
    uintptr_t *params = arg;
    int index = (int)params[0], padded = (int)params[1];
    if (padded) {
        extern PaddedCounter padded_counters[MAX_THREADS];
        for (uint64_t j = 0; j < REPEATS; ++j) ++padded_counters[index].value;
    } else {
        extern Counter counters[MAX_THREADS];
        for (uint64_t j = 0; j < REPEATS; ++j) ++counters[index].value;
    }
    return NULL;
}

Counter counters[MAX_THREADS];
PaddedCounter padded_counters[MAX_THREADS];

static double false_case(int count, int padded) {
    pthread_t threads[MAX_THREADS];
    uintptr_t args[MAX_THREADS][2];
    memset(counters, 0, sizeof counters); memset(padded_counters, 0, sizeof padded_counters);
    double start = now_sec();
    for (int i = 0; i < count; ++i) {
        args[i][0] = (uintptr_t)i; args[i][1] = (uintptr_t)padded;
        check_pthread(pthread_create(&threads[i], NULL, false_worker, args[i]), "pthread_create");
    }
    for (int i = 0; i < count; ++i) check_pthread(pthread_join(threads[i], NULL), "pthread_join");
    double elapsed = now_sec() - start;
    for (int i = 0; i < count; ++i) {
        uint64_t value = padded ? padded_counters[i].value : counters[i].value;
        if (value != REPEATS) { fprintf(stderr, "bad counter\n"); exit(1); }
    }
    return elapsed;
}

static int false_sharing(int count) {
    if (count < 2 || count > MAX_THREADS) return 2;
    double adjacent = false_case(count, 0), separated = false_case(count, 1);
    printf("threads=%d increments_each=%" PRIu64 " adjacent_sec=%.6f padded_64B_sec=%.6f\n", count, REPEATS, adjacent, separated);
    return 0;
}

static atomic_int clone_done = 0;
static int clone_shared_value = 0;

static int clone_thread(void *arg) {
    (void)arg;
    clone_shared_value = 42;
    atomic_store_explicit(&clone_done, 1, memory_order_release);
    return 0;
}

static int clone_demo(void) {
    void *stack = malloc(CLONE_STACK_BYTES);
    if (!stack) { perror("malloc clone stack"); return 1; }
    void *top = (char *)stack + CLONE_STACK_BYTES;
    int flags = CLONE_VM | CLONE_FS | CLONE_FILES | CLONE_SIGHAND | CLONE_THREAD | CLONE_SYSVSEM;
    int tid = clone(clone_thread, top, flags, NULL);
    if (tid < 0) { perror("clone"); free(stack); return 1; }
    while (!atomic_load_explicit(&clone_done, memory_order_acquire)) sched_yield();
    printf("clone flags=CLONE_VM|CLONE_FS|CLONE_FILES|CLONE_SIGHAND|CLONE_THREAD|CLONE_SYSVSEM; tid=%d; shared_value=%d\n", tid, clone_shared_value);
    free(stack);
    return clone_shared_value == 42 ? 0 : 1;
}

int main(int argc, char **argv) {
    if (argc == 3 && strcmp(argv[1], "scale") == 0) return scale(atoi(argv[2]));
    if (argc == 2 && strcmp(argv[1], "creation") == 0) return creation_cost();
    if (argc == 3 && strcmp(argv[1], "false-sharing") == 0) return false_sharing(atoi(argv[2]));
    if (argc == 2 && strcmp(argv[1], "clone-demo") == 0) return clone_demo();
    fprintf(stderr, "usage: %s scale N | creation | false-sharing N | clone-demo\n", argv[0]);
    return 2;
}
