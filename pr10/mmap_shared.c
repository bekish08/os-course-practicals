#define _GNU_SOURCE
#include <errno.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

#define MAP_BYTES 4096
#define PARENT_HINT ((void *)UINT64_C(0x500000000000))
#define CHILD_HINT  ((void *)UINT64_C(0x510000000000))

typedef struct { volatile uint64_t value; } SharedData;
typedef struct { uintptr_t address; uint64_t pfn; int present; } ProbeResult;

static void *map_at(int fd, void *hint) {
#ifdef MAP_FIXED_NOREPLACE
    void *mapped = mmap(hint, MAP_BYTES, PROT_READ | PROT_WRITE,
                        MAP_SHARED | MAP_FIXED_NOREPLACE, fd, 0);
    if (mapped != MAP_FAILED) return mapped;
    if (errno != EEXIST && errno != EINVAL) return MAP_FAILED;
#endif
    return mmap(NULL, MAP_BYTES, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
}

static ProbeResult probe_frame(const void *ptr) {
    ProbeResult result = {.address = (uintptr_t)ptr, .pfn = 0, .present = 0};
    long page_size = sysconf(_SC_PAGESIZE);
    FILE *file = fopen("/proc/self/pagemap", "rb");
    if (file == NULL || page_size <= 0) { if (file) fclose(file); return result; }
    uint64_t entry = 0;
    uint64_t index = result.address / (uintptr_t)page_size;
    if (fseeko(file, (off_t)(index * sizeof(entry)), SEEK_SET) == 0 &&
        fread(&entry, sizeof(entry), 1, file) == 1) {
        result.present = (int)((entry >> 63) & 1U);
        result.pfn = entry & ((UINT64_C(1) << 55) - 1);
    }
    fclose(file);
    return result;
}

static void print_probe(const char *label, ProbeResult result) {
    printf("%s virtual address=0x%" PRIxPTR ", present=%s, ", label,
           result.address, result.present ? "yes" : "no");
    if (result.pfn) printf("PFN=0x%" PRIx64 "\n", result.pfn);
    else puts("PFN unavailable/masked");
}

int main(void) {
    char path[] = "/tmp/os10-shared-XXXXXX";
    int fd = mkstemp(path);
    if (fd < 0) { perror("mkstemp"); return 1; }
    unlink(path);
    if (ftruncate(fd, MAP_BYTES) != 0) { perror("ftruncate"); close(fd); return 1; }
    int channel[2];
    if (pipe(channel) != 0) { perror("pipe"); close(fd); return 1; }
    SharedData *parent = map_at(fd, PARENT_HINT);
    if (parent == MAP_FAILED) { perror("mmap parent"); close(fd); return 1; }
    parent->value = 0;
    pid_t child = fork();
    if (child < 0) { perror("fork"); return 1; }
    if (child == 0) {
        close(channel[0]);
        munmap(parent, MAP_BYTES); /* remove inherited view; map the file at another VA */
        SharedData *view = map_at(fd, CHILD_HINT);
        if (view == MAP_FAILED) _exit(2);
        view->value = UINT64_C(0xC0FFEE);
        ProbeResult result = probe_frame((const void *)&view->value);
        ssize_t sent = write(channel[1], &result, sizeof(result));
        if (sent != (ssize_t)sizeof(result)) _exit(3);
        munmap(view, MAP_BYTES);
        close(channel[1]); close(fd);
        _exit(0);
    }
    close(channel[1]);
    ProbeResult child_result = {0};
    ssize_t got = read(channel[0], &child_result, sizeof(child_result));
    int status = 0;
    waitpid(child, &status, 0);
    ProbeResult parent_result = probe_frame((const void *)&parent->value);
    printf("parent value=0x%" PRIx64 "\n", parent->value);
    print_probe("parent", parent_result);
    print_probe("child ", child_result);
    printf("shared value visible in both processes: %s\n",
           got == (ssize_t)sizeof(child_result) && parent->value == UINT64_C(0xC0FFEE) ? "yes" : "no");
    if (parent_result.pfn && child_result.pfn)
        printf("same physical frame: %s\n", parent_result.pfn == child_result.pfn ? "yes" : "no");
    else
        puts("same frame is implied by shared file mapping, but PFN comparison is restricted");
    munmap(parent, MAP_BYTES); close(channel[0]); close(fd);
    return WIFEXITED(status) ? WEXITSTATUS(status) : 1;
}
