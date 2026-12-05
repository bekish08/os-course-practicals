CC ?= cc
CFLAGS ?= -std=c11 -O2 -Wall -Wextra -Wpedantic

.PHONY: all clean benchmark plot traces
all: copybench

copybench: copybench.c
	$(CC) $(CFLAGS) -o $@ $<

benchmark: copybench
	python3 benchmark.py

plot:
	python3 plot_results.py

traces: copybench
	bash traces.sh

clean:
	rm -f copybench
