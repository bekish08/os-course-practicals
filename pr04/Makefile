CC ?= gcc
CFLAGS ?= -O2 -std=c11 -Wall -Wextra -Wpedantic -pthread

.PHONY: all clean
all: threads_bench

threads_bench: threads_bench.c
	$(CC) $(CFLAGS) -o $@ $<

clean:
	rm -f threads_bench
