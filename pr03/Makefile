CC ?= gcc
CFLAGS ?= -O2 -std=c11 -Wall -Wextra -Wpedantic

.PHONY: all clean
all: myshell

myshell: myshell.c
	$(CC) $(CFLAGS) -o $@ $<

clean:
	rm -f myshell
