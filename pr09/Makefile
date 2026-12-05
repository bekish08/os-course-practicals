CC ?= cc
CFLAGS ?= -std=c11 -O2 -Wall -Wextra -Wpedantic

.PHONY: all clean valgrind leak-demo uaf-demo benchmarks
all: allocator_bench

allocator_bench: allocator.c
	$(CC) $(CFLAGS) -o $@ $<

benchmarks: allocator_bench
	bash benchmark.sh first

valgrind: allocator_bench
	valgrind --tool=memcheck --leak-check=full --show-leak-kinds=all --error-exitcode=1 ./allocator_bench --allocator my --scenario mixed --strategy first

leak-demo: allocator_bench
	./allocator_bench --allocator my --scenario small --leak-demo

uaf-demo: allocator_bench
	./allocator_bench --allocator my --scenario small --uaf-demo

clean:
	rm -f allocator_bench allocator_bench-vg
