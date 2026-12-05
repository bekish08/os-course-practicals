#define _GNU_SOURCE
#include <errno.h>
#include <inttypes.h>
#include <malloc.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <time.h>
#include <unistd.h>

#define ALIGNMENT ((size_t)_Alignof(max_align_t))
#define MAGIC UINT64_C(0xA110CA7E5AFECAFE)
#define POISON_BYTE 0xDD
#define MAX_SLOTS 120000
#define SMALL_COUNT 12000
#define MIXED_COUNT 8000
#define LARGE_COUNT 64

typedef struct Block {
    size_t capacity;
    size_t requested;
    size_t poison_size;
    bool is_free;
    uint64_t magic;
    struct Block *prev;
    struct Block *next;
} Block;

#define HEADER_SIZE (((sizeof(Block) + ALIGNMENT - 1) / ALIGNMENT) * ALIGNMENT)

typedef enum { FIT_FIRST, FIT_BEST } FitStrategy;
typedef enum { ALLOC_MY, ALLOC_LIBC } AllocatorKind;
typedef enum { SCENARIO_SMALL, SCENARIO_MIXED, SCENARIO_LARGE } Scenario;

static unsigned char *arena;
static size_t arena_bytes;
static Block *head;
static FitStrategy fit_strategy = FIT_FIRST;
static AllocatorKind allocator_kind = ALLOC_MY;
static size_t invalid_frees;
static size_t use_after_free_warnings;
static void *leaked_demo_ptr;

static size_t align_up(size_t value) {
    if (value > SIZE_MAX - (ALIGNMENT - 1)) return 0;
    return (value + ALIGNMENT - 1) & ~(ALIGNMENT - 1);
}

static void *block_data(Block *block) {
    return (unsigned char *)block + HEADER_SIZE;
}

static bool my_init(size_t bytes) {
    arena_bytes = bytes;
    arena = mmap(NULL, arena_bytes, PROT_READ | PROT_WRITE,
                 MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (arena == MAP_FAILED) {
        arena = NULL;
        perror("mmap");
        return false;
    }
    head = (Block *)arena;
    *head = (Block){.capacity = arena_bytes - HEADER_SIZE, .requested = 0,
                    .poison_size = 0, .is_free = true, .magic = MAGIC,
                    .prev = NULL, .next = NULL};
    return true;
}

static void check_poison(Block *block) {
    if (block->poison_size == 0) return;
    const unsigned char *bytes = block_data(block);
    for (size_t i = 0; i < block->poison_size; ++i) {
        if (bytes[i] != POISON_BYTE) {
            ++use_after_free_warnings;
            fprintf(stderr, "allocator: possible use-after-free at %p (offset %zu)\n",
                    (void *)(bytes + i), i);
            break;
        }
    }
    block->poison_size = 0;
}

static Block *choose_block(size_t wanted) {
    Block *choice = NULL;
    for (Block *block = head; block != NULL; block = block->next) {
        if (!block->is_free || block->capacity < wanted) continue;
        if (fit_strategy == FIT_FIRST) return block;
        if (choice == NULL || block->capacity < choice->capacity) choice = block;
    }
    return choice;
}

static void split_block(Block *block, size_t wanted) {
    if (block->capacity < wanted + HEADER_SIZE + ALIGNMENT) return;
    size_t remainder = block->capacity - wanted - HEADER_SIZE;
    Block *tail = (Block *)((unsigned char *)block_data(block) + wanted);
    *tail = (Block){.capacity = remainder, .requested = 0, .poison_size = 0,
                    .is_free = true, .magic = MAGIC, .prev = block,
                    .next = block->next};
    if (tail->next != NULL) tail->next->prev = tail;
    block->next = tail;
    block->capacity = wanted;
}

static void *my_malloc(size_t size) {
    if (size == 0) size = 1;
    size_t wanted = align_up(size);
    if (wanted == 0) return NULL;
    Block *block = choose_block(wanted);
    if (block == NULL) return NULL;
    check_poison(block);
    split_block(block, wanted);
    block->is_free = false;
    block->requested = size;
    return block_data(block);
}

static Block *block_from_ptr(void *ptr) {
    if (ptr == NULL || arena == NULL) return NULL;
    uintptr_t p = (uintptr_t)ptr;
    uintptr_t base = (uintptr_t)arena;
    if (p < base + HEADER_SIZE || p >= base + arena_bytes) return NULL;
    Block *block = (Block *)(p - HEADER_SIZE);
    if (block->magic != MAGIC || block_data(block) != ptr) return NULL;
    return block;
}

static void merge_forward(Block *block) {
    while (block->next != NULL && block->next->is_free) {
        Block *next = block->next;
        check_poison(next);
        block->capacity += HEADER_SIZE + next->capacity;
        block->next = next->next;
        if (block->next != NULL) block->next->prev = block;
        next->magic = 0;
    }
}

static void my_free(void *ptr) {
    if (ptr == NULL) return;
    Block *block = block_from_ptr(ptr);
    if (block == NULL || block->is_free) {
        ++invalid_frees;
        fprintf(stderr, "allocator: invalid or double free at %p\n", ptr);
        return;
    }
    block->poison_size = block->requested;
    memset(ptr, POISON_BYTE, block->requested);
    block->requested = 0;
    block->is_free = true;
    if (block->prev != NULL && block->prev->is_free) {
        Block *previous = block->prev;
        previous->capacity += HEADER_SIZE + block->capacity;
        previous->next = block->next;
        if (previous->next != NULL) previous->next->prev = previous;
        block->magic = 0;
        block = previous;
    }
    merge_forward(block);
}

static void *my_realloc(void *ptr, size_t size) {
    if (ptr == NULL) return my_malloc(size);
    if (size == 0) {
        my_free(ptr);
        return NULL;
    }
    Block *block = block_from_ptr(ptr);
    if (block == NULL || block->is_free) {
        ++invalid_frees;
        fprintf(stderr, "allocator: invalid pointer passed to realloc\n");
        return NULL;
    }
    size_t wanted = align_up(size);
    if (wanted == 0) return NULL;
    size_t old_requested = block->requested;
    if (wanted <= block->capacity) {
        size_t old_capacity = block->capacity;
        split_block(block, wanted);
        if (block->capacity < old_capacity && block->next != NULL) {
            block->next->is_free = true;
            block->next->requested = 0;
            merge_forward(block->next);
        }
        block->requested = size;
        return ptr;
    }
    if (block->next != NULL && block->next->is_free &&
        block->capacity + HEADER_SIZE + block->next->capacity >= wanted) {
        Block *next = block->next;
        check_poison(next);
        block->capacity += HEADER_SIZE + next->capacity;
        block->next = next->next;
        if (block->next != NULL) block->next->prev = block;
        next->magic = 0;
        split_block(block, wanted);
        block->requested = size;
        return ptr;
    }
    void *replacement = my_malloc(size);
    if (replacement == NULL) return NULL;
    memcpy(replacement, ptr, old_requested < size ? old_requested : size);
    my_free(ptr);
    return replacement;
}

static double my_external_fragmentation(void) {
    size_t total = 0, largest = 0;
    for (Block *block = head; block != NULL; block = block->next) {
        if (block->is_free) {
            total += block->capacity;
            if (block->capacity > largest) largest = block->capacity;
        }
    }
    return total == 0 ? 0.0 : 1.0 - (double)largest / (double)total;
}

static size_t my_internal_fragmentation(void) {
    size_t slack = 0;
    for (Block *block = head; block != NULL; block = block->next)
        if (!block->is_free && block->capacity >= block->requested)
            slack += block->capacity - block->requested;
    return slack;
}

static size_t my_live_allocations(size_t *bytes) {
    size_t count = 0;
    *bytes = 0;
    for (Block *block = head; block != NULL; block = block->next) {
        if (!block->is_free) {
            ++count;
            *bytes += block->requested;
        }
    }
    return count;
}

static size_t total_requested_bytes(void **slots, const size_t *sizes, size_t count) {
    size_t total = 0;
    for (size_t i = 0; i < count; ++i)
        if (slots[i] != NULL) total += sizes[i];
    return total;
}

static double libc_external_fragmentation(void) {
    struct mallinfo2 info = mallinfo2();
    if (info.fordblks == 0) return 0.0;
    double ratio = 1.0 - (double)info.keepcost / (double)info.fordblks;
    return ratio < 0.0 ? 0.0 : ratio;
}

static size_t libc_internal_fragmentation(void **slots, const size_t *sizes, size_t count) {
    size_t slack = 0;
    for (size_t i = 0; i < count; ++i) {
        if (slots[i] != NULL) {
            size_t usable = malloc_usable_size(slots[i]);
            if (usable > sizes[i]) slack += usable - sizes[i];
        }
    }
    return slack;
}

static double now_seconds(void) {
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC, &ts) != 0) return 0.0;
    return (double)ts.tv_sec + (double)ts.tv_nsec / 1e9;
}

static long peak_rss_kb(void) {
    struct rusage usage;
    if (getrusage(RUSAGE_SELF, &usage) != 0) return -1;
    return usage.ru_maxrss;
}

static void *allocate(size_t size) {
    return allocator_kind == ALLOC_MY ? my_malloc(size) : malloc(size);
}

static void release(void *ptr) {
    if (allocator_kind == ALLOC_MY) my_free(ptr);
    else free(ptr);
}

static void touch_allocation(void *ptr, size_t size) {
    volatile unsigned char *bytes = (volatile unsigned char *)ptr;
    for (size_t i = 0; i < size; i += 4096) bytes[i] = (unsigned char)(i / 4096);
    if (size > 0) bytes[size - 1] = 0x5A;
}

static void *resize_allocation(void *ptr, size_t size) {
    return allocator_kind == ALLOC_MY ? my_realloc(ptr, size) : realloc(ptr, size);
}

static bool run_scenario(Scenario scenario, const char *scenario_name,
                         void **slots, size_t *sizes, size_t *slot_count,
                         double *elapsed_ms, double *external, size_t *internal) {
    size_t count = scenario == SCENARIO_SMALL ? SMALL_COUNT :
                   scenario == SCENARIO_MIXED ? MIXED_COUNT : LARGE_COUNT;
    double start = now_seconds();
    if (scenario == SCENARIO_SMALL) {
        for (size_t i = 0; i < count; ++i) {
            sizes[i] = 16 + ((i * 37) % 241);
            slots[i] = allocate(sizes[i]);
            if (slots[i] == NULL) return false;
            ((unsigned char *)slots[i])[0] = (unsigned char)i;
        }
        for (size_t i = 0; i < count; i += 2000) {
            size_t grown = sizes[i] + 80;
            void *larger = resize_allocation(slots[i], grown);
            if (larger == NULL || ((unsigned char *)larger)[0] != (unsigned char)i) {
                fprintf(stderr, "realloc lost data during growth\n");
                return false;
            }
            slots[i] = larger;
            sizes[i] = grown;
            size_t shrunk = grown - 8;
            void *smaller = resize_allocation(slots[i], shrunk);
            if (smaller == NULL || ((unsigned char *)smaller)[0] != (unsigned char)i) {
                fprintf(stderr, "realloc lost data during shrink\n");
                return false;
            }
            slots[i] = smaller;
            sizes[i] = shrunk;
        }
    } else if (scenario == SCENARIO_MIXED) {
        for (size_t i = 0; i < count; ++i) {
            sizes[i] = 32 + ((i * 7919) % 3969);
            slots[i] = allocate(sizes[i]);
            if (slots[i] == NULL) return false;
            ((unsigned char *)slots[i])[0] = (unsigned char)i;
        }
        for (size_t i = 1; i < count; i += 2) {
            release(slots[i]);
            slots[i] = NULL;
        }
        if (allocator_kind == ALLOC_MY) {
            *external = my_external_fragmentation();
            *internal = my_internal_fragmentation();
        } else {
            *external = libc_external_fragmentation();
            *internal = libc_internal_fragmentation(slots, sizes, count);
        }
        for (size_t i = 1; i < count; i += 2) {
            sizes[i] = 48 + ((i * 127) % 2048);
            slots[i] = allocate(sizes[i]);
            if (slots[i] == NULL) return false;
        }
    } else {
        for (size_t i = 0; i < count; ++i) {
            sizes[i] = 1024 * 1024 + (i % 8) * 128 * 1024;
            slots[i] = allocate(sizes[i]);
            if (slots[i] == NULL) return false;
            touch_allocation(slots[i], sizes[i]);
        }
    }
    if (scenario != SCENARIO_MIXED) {
        if (allocator_kind == ALLOC_MY) *external = my_external_fragmentation();
        else *external = libc_external_fragmentation();
    }
    if (scenario != SCENARIO_MIXED)
        *internal = allocator_kind == ALLOC_MY ? my_internal_fragmentation() :
                    libc_internal_fragmentation(slots, sizes, count);
    *slot_count = count;
    *elapsed_ms = (now_seconds() - start) * 1000.0;
    (void)scenario_name;
    return true;
}

static void print_leak_report(void) {
    size_t bytes = 0;
    size_t count = my_live_allocations(&bytes);
    if (count == 0) printf("leak_detector: no live allocations\n");
    else printf("leak_detector: %zu live allocations, %zu requested bytes\n", count, bytes);
    if (invalid_frees != 0)
        printf("leak_detector: %zu invalid/double frees\n", invalid_frees);
    if (use_after_free_warnings != 0)
        printf("leak_detector: %zu possible use-after-free writes\n", use_after_free_warnings);
}

int main(int argc, char **argv) {
    const char *allocator_arg = "my", *scenario_arg = "small", *strategy_arg = "first";
    bool leak_demo = false, uaf_demo = false;
    for (int i = 1; i < argc; ++i) {
        if (strcmp(argv[i], "--allocator") == 0 && i + 1 < argc) allocator_arg = argv[++i];
        else if (strcmp(argv[i], "--scenario") == 0 && i + 1 < argc) scenario_arg = argv[++i];
        else if (strcmp(argv[i], "--strategy") == 0 && i + 1 < argc) strategy_arg = argv[++i];
        else if (strcmp(argv[i], "--leak-demo") == 0) leak_demo = true;
        else if (strcmp(argv[i], "--uaf-demo") == 0) uaf_demo = true;
        else {
            fprintf(stderr, "usage: %s [--allocator my|libc] [--strategy first|best] [--scenario small|mixed|large] [--leak-demo] [--uaf-demo]\n", argv[0]);
            return 2;
        }
    }
    if (strcmp(allocator_arg, "my") == 0) allocator_kind = ALLOC_MY;
    else if (strcmp(allocator_arg, "libc") == 0) allocator_kind = ALLOC_LIBC;
    else { fprintf(stderr, "unknown allocator: %s\n", allocator_arg); return 2; }
    if (strcmp(strategy_arg, "first") == 0) fit_strategy = FIT_FIRST;
    else if (strcmp(strategy_arg, "best") == 0) fit_strategy = FIT_BEST;
    else { fprintf(stderr, "unknown strategy: %s\n", strategy_arg); return 2; }
    Scenario scenario;
    if (strcmp(scenario_arg, "small") == 0) scenario = SCENARIO_SMALL;
    else if (strcmp(scenario_arg, "mixed") == 0) scenario = SCENARIO_MIXED;
    else if (strcmp(scenario_arg, "large") == 0) scenario = SCENARIO_LARGE;
    else { fprintf(stderr, "unknown scenario: %s\n", scenario_arg); return 2; }

    size_t region_size = scenario == SCENARIO_SMALL ? 8 * 1024 * 1024 :
                         scenario == SCENARIO_MIXED ? 24 * 1024 * 1024 :
                         96 * 1024 * 1024;
    if (allocator_kind == ALLOC_MY && !my_init(region_size)) return 1;
    static void *slots[MAX_SLOTS];
    static size_t sizes[MAX_SLOTS];
    size_t count = 0, internal = 0;
    double elapsed_ms = 0.0, external = 0.0;
    if (!run_scenario(scenario, scenario_arg, slots, sizes, &count,
                      &elapsed_ms, &external, &internal)) {
        fprintf(stderr, "allocation failed in scenario %s\n", scenario_arg);
        return 1;
    }
    size_t live_requested = total_requested_bytes(slots, sizes, count);
    double internal_pct = live_requested == 0 ? 0.0 :
                          100.0 * (double)internal / (double)live_requested;
    printf("scenario=%s allocator=%s strategy=%s elapsed_ms=%.3f peak_rss_kb=%ld external_frag_pct=%.2f internal_frag_pct=%.3f internal_slack_bytes=%zu\n",
           scenario_arg, allocator_arg, strategy_arg, elapsed_ms, peak_rss_kb(),
           external * 100.0, internal_pct, internal);
    for (size_t i = 0; i < count; ++i) {
        if (slots[i] != NULL) {
            release(slots[i]);
            slots[i] = NULL;
        }
    }
    if (allocator_kind == ALLOC_MY && leak_demo) {
        leaked_demo_ptr = my_malloc(123);
        if (leaked_demo_ptr == NULL) return 1;
    }
    if (allocator_kind == ALLOC_MY && uaf_demo) {
        unsigned char *ptr = my_malloc(32);
        if (ptr == NULL) return 1;
        my_free(ptr);
        ptr[0] = 0x42;
        void *again = my_malloc(16);
        if (again == NULL) return 1;
        my_free(again);
    }
    if (allocator_kind == ALLOC_MY) {
        print_leak_report();
        if (munmap(arena, arena_bytes) != 0) perror("munmap");
    }
    return 0;
}
