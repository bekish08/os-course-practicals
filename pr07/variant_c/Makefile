CC = gcc
CFLAGS = -std=c11 -O2 -Wall -Wextra -Wpedantic -pthread
LDLIBS = -lrt -pthread

all: ipc_bench
ipc_bench: ipc_bench.c
	$(CC) $(CFLAGS) $< -o $@ $(LDLIBS)
clean:
	rm -f ipc_bench
.PHONY: all clean
