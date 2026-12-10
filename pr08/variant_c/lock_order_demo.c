#include <pthread.h>
#include <stdio.h>

static pthread_mutex_t a=PTHREAD_MUTEX_INITIALIZER;
static pthread_mutex_t b=PTHREAD_MUTEX_INITIALIZER;
static void *ab(void *unused){(void)unused;pthread_mutex_lock(&a);pthread_mutex_lock(&b);pthread_mutex_unlock(&b);pthread_mutex_unlock(&a);return NULL;}
static void *ba(void *unused){(void)unused;pthread_mutex_lock(&b);pthread_mutex_lock(&a);pthread_mutex_unlock(&a);pthread_mutex_unlock(&b);return NULL;}
int main(void){
    pthread_t t;
    pthread_create(&t,NULL,ab,NULL);pthread_join(t,NULL);
    pthread_create(&t,NULL,ba,NULL);pthread_join(t,NULL);
    puts("both lock orders completed sequentially; run under Helgrind to detect the order inversion");
    pthread_mutex_destroy(&a);pthread_mutex_destroy(&b);return 0;
}
