#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <mqueue.h>
#include <semaphore.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#define DEFAULT_TOTAL (64ULL * 1024 * 1024)
#define MQ_LIMIT 8192
static char shm_name[64], mq_name[64];
static volatile sig_atomic_t stopping = 0;
static volatile sig_atomic_t child_pid = -1;
static void on_term(int sig) { (void)sig; stopping = 1; }
static double now_sec(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t); return t.tv_sec+t.tv_nsec/1e9; }
static void fill(char *p,size_t n) { for(size_t i=0;i<n;i++) p[i]=(char)(i&0xff); }
static int write_all(int fd,const char *p,size_t n) { while(n){ssize_t k=write(fd,p,n);if(k<0){if(errno==EINTR)continue;return -1;}p+=k;n-=(size_t)k;}return 0; }
static int read_all(int fd,char *p,size_t n) { while(n){ssize_t k=read(fd,p,n);if(k<0){if(errno==EINTR)continue;return -1;}if(k==0)return -1;p+=k;n-=(size_t)k;}return 0; }

static int run_stream(const char *mode,size_t block,uint64_t total) {
    int fds[2];
    if(!strcmp(mode,"pipe")) { if(pipe(fds)) return -1; }
    else if(socketpair(AF_UNIX,SOCK_STREAM,0,fds)) return -1;
    char *buf=malloc(block); if(!buf)return -1; fill(buf,block);
    uint64_t blocks=total/block; pid_t pid=fork(); if(pid<0)return -1;
    if(pid==0){child_pid=0;close(fds[1]);char *r=malloc(block);uint64_t sum=0;for(uint64_t i=0;i<blocks;i++){if(read_all(fds[0],r,block))_exit(2);sum+=(unsigned char)r[i%block];}close(fds[0]);free(r);_exit((sum==0xffffffffffffffffULL)?3:0);}
    child_pid=pid;close(fds[0]);double t=now_sec();for(uint64_t i=0;i<blocks;i++)if(write_all(fds[1],buf,block)){kill(pid,SIGTERM);return -1;}close(fds[1]);int st;waitpid(pid,&st,0);child_pid=-1;double elapsed=now_sec()-t;free(buf);
    if(!WIFEXITED(st)||WEXITSTATUS(st))return -1;
    printf("%s block=%zu bytes total=%llu throughput=%.2f MB/s avg_block_latency=%.3f us\n",mode,block,(unsigned long long)total,total/1e6/elapsed,elapsed*1e6/blocks);return 0;
}

static int run_mq(size_t block,uint64_t total) {
    struct mq_attr attr={0}; attr.mq_maxmsg=10; attr.mq_msgsize=MQ_LIMIT;
    snprintf(mq_name,sizeof(mq_name),"/pr07_%ld",(long)getpid()); mq_unlink(mq_name);
    mqd_t q=mq_open(mq_name,O_CREAT|O_RDWR,0600,&attr);if(q==(mqd_t)-1){perror("mq_open");return -1;}
    char *buf=malloc(block);if(!buf)return -1;fill(buf,block);
    uint64_t blocks=total/block, per=(block+MQ_LIMIT-1)/MQ_LIMIT;pid_t pid=fork();if(pid<0)return -1;
    if(pid==0){child_pid=0;char *r=malloc(MQ_LIMIT);uint64_t sum=0;for(uint64_t i=0;i<blocks*per;i++){ssize_t n=mq_receive(q,r,MQ_LIMIT,NULL);if(n<0)_exit(2);sum+=(unsigned char)r[i%(size_t)n];}free(r);_exit((sum==0xffffffffffffffffULL)?3:0);}
    double t=now_sec();for(uint64_t b=0;b<blocks;b++){size_t left=block;char *p=buf;while(left){size_t n=left>MQ_LIMIT?MQ_LIMIT:left;if(mq_send(q,p,n,0)){kill(pid,SIGTERM);return -1;}p+=n;left-=n;}}
    child_pid=pid;int st;waitpid(pid,&st,0);child_pid=-1;double elapsed=now_sec()-t;mq_close(q);mq_unlink(mq_name);free(buf);
    if(!WIFEXITED(st)||WEXITSTATUS(st))return -1;
    printf("posix_mq block=%zu bytes total=%llu throughput=%.2f MB/s avg_block_latency=%.3f us (kernel max message=%d)\n",block,(unsigned long long)total,total/1e6/elapsed,elapsed*1e6/blocks,MQ_LIMIT);return 0;
}

typedef struct { sem_t ready, free_slot; } sem_header;
static int run_shm(size_t block,uint64_t total) {
    snprintf(shm_name,sizeof(shm_name),"/pr07_shm_%ld",(long)getpid());shm_unlink(shm_name);
    size_t size=sizeof(sem_header)+block;int fd=shm_open(shm_name,O_CREAT|O_EXCL|O_RDWR,0600);if(fd<0)return -1;
    if(ftruncate(fd,(off_t)size)){perror("ftruncate");return -1;}
    char *mem=mmap(NULL,size,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);close(fd);if(mem==MAP_FAILED)return -1;
    sem_header *h=(sem_header*)mem;char *data=mem+sizeof(*h);
    if(sem_init(&h->ready,1,0)||sem_init(&h->free_slot,1,1))return -1;
    char *buf=malloc(block);if(!buf)return -1;fill(buf,block);uint64_t blocks=total/block;pid_t pid=fork();if(pid<0)return -1;
    if(pid==0){child_pid=0;volatile uint64_t sum=0;for(uint64_t b=0;b<blocks;b++){if(sem_wait(&h->ready))_exit(2);sum+=(unsigned char)data[b%block];if(sem_post(&h->free_slot))_exit(3);}_exit(sum==UINT64_MAX?4:0);}
    double t=now_sec();for(uint64_t b=0;b<blocks;b++){if(sem_wait(&h->free_slot)){kill(pid,SIGTERM);return -1;}memcpy(data,buf,block);sem_post(&h->ready);}
    child_pid=pid;int st;waitpid(pid,&st,0);child_pid=-1;double elapsed=now_sec()-t;free(buf);
    sem_destroy(&h->ready);sem_destroy(&h->free_slot);munmap(mem,size);shm_unlink(shm_name);
    if(!WIFEXITED(st)||WEXITSTATUS(st))return -1;
    printf("shm+semaphore block=%zu bytes total=%llu throughput=%.2f MB/s avg_block_latency=%.3f us\n",block,(unsigned long long)total,total/1e6/elapsed,elapsed*1e6/blocks);return 0;
}

static void cleanup(void) { if(shm_name[0])shm_unlink(shm_name);if(mq_name[0])mq_unlink(mq_name); }
static void term_handler(int sig) {
    on_term(sig);
    if(child_pid>0){kill((pid_t)child_pid,SIGTERM);waitpid((pid_t)child_pid,NULL,0);}
    cleanup();_exit(128+sig);
}
int main(int argc,char **argv) {
    signal(SIGTERM,term_handler);atexit(cleanup);
    if(argc!=4){fprintf(stderr,"usage: %s pipe|posix_mq|shm|unix_socket BLOCK_BYTES TOTAL_BYTES\n",argv[0]);return 2;}
    const char *mode=argv[1];size_t block=(size_t)strtoull(argv[2],NULL,10);uint64_t total=strtoull(argv[3],NULL,10);
    if(!block||!total||total%block){fprintf(stderr,"total must be a positive multiple of block size\n");return 2;}
    if(!strcmp(mode,"pipe")||!strcmp(mode,"unix_socket"))return run_stream(mode,block,total)?1:0;
    if(!strcmp(mode,"posix_mq"))return run_mq(block,total)?1:0;
    if(!strcmp(mode,"shm"))return run_shm(block,total)?1:0;
    fprintf(stderr,"unknown mechanism\n");return 2;
}
