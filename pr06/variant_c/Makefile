CC = gcc
CFLAGS = -std=c11 -O2 -Wall -Wextra -Wpedantic -pthread

all: lock_bench rw_starvation
lock_bench: lock_bench.c
	$(CC) $(CFLAGS) $< -o $@
rw_starvation: rw_starvation.c
	$(CC) $(CFLAGS) $< -o $@
clean:
	rm -f lock_bench rw_starvation
.PHONY: all clean
