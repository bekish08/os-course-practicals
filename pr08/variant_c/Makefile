CC = gcc
CFLAGS = -std=c11 -O2 -Wall -Wextra -Wpedantic -pthread

all: philosophers lock_order_demo
philosophers: philosophers.c
	$(CC) $(CFLAGS) $< -o $@
lock_order_demo: lock_order_demo.c
	$(CC) $(CFLAGS) $< -o $@
tsan: philosophers.c
	$(CC) -std=c11 -O1 -g -Wall -Wextra -pthread -fsanitize=thread $< -o philosophers_tsan
clean:
	rm -f philosophers philosophers_tsan lock_order_demo
.PHONY: all tsan clean
