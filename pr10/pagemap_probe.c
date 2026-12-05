#define _GNU_SOURCE
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static void show_mapping(uintptr_t address) {
    FILE *maps = fopen("/proc/self/maps", "r");
    if (maps == NULL) { perror("/proc/self/maps"); return; }
    char *line = NULL;
    size_t cap = 0;
    while (getline(&line, &cap, maps) != -1) {
        unsigned long long start = 0, end = 0;
        if (sscanf(line, "%llx-%llx", &start, &end) == 2 &&
            address >= (uintptr_t)start && address < (uintptr_t)end) {
            printf("mapping: %s", line);
            break;
        }
    }
    free(line);
    fclose(maps);
}

static int probe(const void *ptr) {
    long page_size = sysconf(_SC_PAGESIZE);
    if (page_size <= 0) { fprintf(stderr, "cannot read system page size\n"); return 1; }
    uintptr_t address = (uintptr_t)ptr;
    uint64_t entry = 0;
    uint64_t index = address / (uintptr_t)page_size;
    FILE *pagemap = fopen("/proc/self/pagemap", "rb");
    if (pagemap == NULL) { perror("/proc/self/pagemap"); return 1; }
    if (fseeko(pagemap, (off_t)(index * sizeof(entry)), SEEK_SET) != 0 ||
        fread(&entry, sizeof(entry), 1, pagemap) != 1) {
        perror("read pagemap"); fclose(pagemap); return 1;
    }
    fclose(pagemap);
    int present = (int)((entry >> 63) & 1U);
    uint64_t pfn = entry & ((UINT64_C(1) << 55) - 1);
    printf("virtual address: 0x%" PRIxPTR "\n", address);
    printf("system page size: %ld bytes\n", page_size);
    show_mapping(address);
    printf("pagemap present: %s\n", present ? "yes" : "no");
    if (!present) {
        puts("page is not resident; touch it before probing");
    } else if (pfn == 0) {
        puts("PFN is masked by the kernel; physical frame cannot be read here");
    } else {
        uint64_t physical = pfn * (uint64_t)page_size + address % (uintptr_t)page_size;
        printf("PFN: 0x%" PRIx64 "\nphysical address: 0x%" PRIx64 "\n", pfn, physical);
    }
    return 0;
}

int main(void) {
    volatile int value = 42;
    return probe((const void *)&value);
}
