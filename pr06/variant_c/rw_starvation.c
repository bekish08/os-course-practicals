#define _POSIX_C_SOURCE 200809L
#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>
#include <time.h>

static pthread_mutex_t m = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t cv = PTHREAD_COND_INITIALIZER;
static pthread_mutex_t gate = PTHREAD_MUTEX_INITIALIZER;
static int active_readers = 0, active_writer = 0;
static int fair_mode = 0;
static atomic_int first_entered = 0, release_first = 0;
static atomic_int writer_queued = 0, writer_acquired = 0, late_entered = 0;
static atomic_int order_counter = 0, writer_order = 0, late_order = 0;
static double writer_wait = 0;

static double now_sec(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t); return t.tv_sec+t.tv_nsec/1e9; }
static void rdlock(void) {
    if (fair_mode) pthread_mutex_lock(&gate);
    pthread_mutex_lock(&m);
    while (active_writer) pthread_cond_wait(&cv,&m);
    ++active_readers;
    pthread_mutex_unlock(&m);
    if (fair_mode) pthread_mutex_unlock(&gate);
}
static void rdunlock(void) {
    pthread_mutex_lock(&m); --active_readers;
    if (!active_readers) pthread_cond_broadcast(&cv);
    pthread_mutex_unlock(&m);
}
static void wrlock(void) {
    if (fair_mode) pthread_mutex_lock(&gate); /* a queued writer closes the gate to later readers */
    pthread_mutex_lock(&m);
    while (active_writer || active_readers) pthread_cond_wait(&cv,&m);
    active_writer=1;
    pthread_mutex_unlock(&m);
}
static void wrunlock(void) {
    pthread_mutex_lock(&m); active_writer=0; pthread_cond_broadcast(&cv); pthread_mutex_unlock(&m);
    if (fair_mode) pthread_mutex_unlock(&gate);
}
static void *first_reader(void *unused) {
    (void)unused; rdlock(); atomic_store(&first_entered,1);
    while (!atomic_load(&release_first)) { }
    rdunlock(); return NULL;
}
static void *writer(void *unused) {
    (void)unused; atomic_store(&writer_queued,1); double t=now_sec(); wrlock(); writer_wait=now_sec()-t;
    writer_order=atomic_fetch_add(&order_counter,1)+1; atomic_store(&writer_acquired,1);
    struct timespec hold={0,20000000}; nanosleep(&hold,NULL); wrunlock(); return NULL;
}
static void *late_reader(void *unused) {
    (void)unused; while (!atomic_load(&writer_queued)) { }
    rdlock(); late_order=atomic_fetch_add(&order_counter,1)+1; atomic_store(&late_entered,1); rdunlock(); return NULL;
}
int main(int argc,char **argv) {
    if (argc!=2) { fprintf(stderr,"usage: %s reader-priority|fair\n",argv[0]); return 2; }
    fair_mode = argv[1][0]=='f';
    pthread_t first,w,l;
    pthread_create(&first,NULL,first_reader,NULL);
    while (!atomic_load(&first_entered)) { }
    pthread_create(&w,NULL,writer,NULL);
    while (!atomic_load(&writer_queued)) { }
    pthread_create(&l,NULL,late_reader,NULL);
    if (fair_mode) { struct timespec d={0,50000000}; nanosleep(&d,NULL); }
    else { while (!atomic_load(&late_entered)) { } }
    atomic_store(&release_first,1);
    pthread_join(first,NULL); pthread_join(w,NULL); pthread_join(l,NULL);
    printf("mode=%s writer_wait=%.6f s late_reader_order=%d writer_order=%d late_reader_passed_waiting_writer=%s\n",
      fair_mode?"fair":"reader-priority",writer_wait,late_order,writer_order,
      late_order<writer_order?"yes":"no");
    pthread_mutex_destroy(&m); pthread_cond_destroy(&cv); pthread_mutex_destroy(&gate);
    return 0;
}
