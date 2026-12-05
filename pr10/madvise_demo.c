#define _GNU_SOURCE
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <unistd.h>

#define REGION_BYTES ((size_t)128 * 1024 * 1024)

static size_t anon_huge_pages_kb(void *region) {
    FILE *smaps = fopen("/proc/self/smaps", "r");
    if (smaps == NULL) return 0;
    char *line = NULL;
    size_t cap = 0, result = 0;
    int in_target = 0;
    uintptr_t target = (uintptr_t)region;
    while (getline(&line, &cap, smaps) != -1) {
        unsigned long long start = 0, end = 0;
        if (sscanf(line, "%llx-%llx", &start, &end) == 2) {
            in_target = target >= (uintptr_t)start && target < (uintptr_t)end;
        } else if (in_target) {
            unsigned long kb = 0;
            if (sscanf(line, "AnonHugePages: %lu kB", &kb) == 1) { result = kb; break; }
        }
    }
    free(line); fclose(smaps);
    return result;
}

int main(void) {
    long page_size = sysconf(_SC_PAGESIZE);
    unsigned char *region = mmap(NULL, REGION_BYTES, PROT_READ | PROT_WRITE,
                                 MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (region == MAP_FAILED) { perror("mmap"); return 1; }
    int advice = madvise(region, REGION_BYTES, MADV_HUGEPAGE);
    if (advice != 0) perror("madvise(MADV_HUGEPAGE)");
    for (size_t i = 0; i < REGION_BYTES; i += (size_t)page_size) region[i] = 1;
    printf("page_size=%ld bytes, MADV_HUGEPAGE=%s, mapping=%p, length=%zu MiB\n",
           page_size, advice == 0 ? "accepted" : "failed", (void *)region,
           REGION_BYTES / (1024 * 1024));
    printf("AnonHugePages for mapping: %zu KiB\n", anon_huge_pages_kb(region));
    puts("MADV_HUGEPAGE is a hint; the kernel is not required to promote this mapping.");
    munmap(region, REGION_BYTES);
    return 0;
}
