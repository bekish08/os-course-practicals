CC ?= cc
CFLAGS ?= -std=c11 -O2 -Wall -Wextra -Wpedantic

PROGRAMS = pagemap_probe mmap_shared page_walk madvise_demo
.PHONY: all clean
all: $(PROGRAMS)

pagemap_probe: pagemap_probe.c
	$(CC) $(CFLAGS) -o $@ $<

mmap_shared: mmap_shared.c
	$(CC) $(CFLAGS) -o $@ $<

page_walk: page_walk.c
	$(CC) $(CFLAGS) -o $@ $<

madvise_demo: madvise_demo.c
	$(CC) $(CFLAGS) -o $@ $<

clean:
	rm -f $(PROGRAMS)
