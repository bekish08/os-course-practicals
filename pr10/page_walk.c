#define _GNU_SOURCE
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>

#define ARRAY_BYTES ((size_t)64 * 1024 * 1024)

static double now_seconds(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (double)ts.tv_sec + (double)ts.tv_nsec / 1e9;
}

int main(int argc, char **argv) {
    if (argc != 2) { fprintf(stderr, "usage: %s page|64\n", argv[0]); return 2; }
    long page_size = sysconf(_SC_PAGESIZE);
    size_t stride = strcmp(argv[1], "page") == 0 ? (size_t)page_size : (size_t)strtoull(argv[1], NULL, 10);
    if (stride == 0 || stride > ARRAY_BYTES) { fprintf(stderr, "invalid stride\n"); return 2; }
    volatile unsigned char *data = mmap(NULL, ARRAY_BYTES, PROT_READ | PROT_WRITE,
                                        MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (data == MAP_FAILED) { perror("mmap"); return 1; }
    for (size_t i = 0; i < ARRAY_BYTES; i += (size_t)page_size) data[i] = (unsigned char)(i / (size_t)page_size + 1);
    size_t passes = stride == (size_t)page_size ? 200 : 3;
    uint64_t checksum = 0, loads = 0;
    double start = now_seconds();
    for (size_t pass = 0; pass < passes; ++pass)
        for (size_t i = 0; i < ARRAY_BYTES; i += stride) { checksum += data[i]; ++loads; }
    double elapsed = now_seconds() - start;
    printf("stride=%zu bytes passes=%zu loads=%" PRIu64 " elapsed_ms=%.3f ns_per_load=%.2f checksum=%" PRIu64 "\n",
           stride, passes, loads, elapsed * 1000.0, elapsed * 1e9 / (double)loads, checksum);
    munmap((void *)data, ARRAY_BYTES);
    return 0;
}
