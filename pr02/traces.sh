#!/usr/bin/env bash
set -euo pipefail
mkdir -p results
TMP_DIR=$(mktemp -d /tmp/pr02-trace.XXXXXX)
trap 'rm -rf "$TMP_DIR"' EXIT
head -c 100M /dev/urandom > "$TMP_DIR/big.bin"
strace -c -o results/strace_readwrite.txt ./copybench readwrite 4096 "$TMP_DIR/big.bin" "$TMP_DIR/rw.out"
cmp "$TMP_DIR/big.bin" "$TMP_DIR/rw.out"
strace -c -o results/strace_stdio.txt ./copybench stdio 4096 "$TMP_DIR/big.bin" "$TMP_DIR/stdio.out"
cmp "$TMP_DIR/big.bin" "$TMP_DIR/stdio.out"
strace -c -o results/strace_syscall.txt ./copybench syscall 65536 "$TMP_DIR/big.bin" "$TMP_DIR/syscall.out"
cmp "$TMP_DIR/big.bin" "$TMP_DIR/syscall.out"
strace -c -o results/strace_stdio_1.txt ./copybench stdio 1 "$TMP_DIR/big.bin" "$TMP_DIR/stdio1.out"
cmp "$TMP_DIR/big.bin" "$TMP_DIR/stdio1.out"
for i in 1 2 3; do
  ./copybench syscall 65536 "$TMP_DIR/big.bin" "$TMP_DIR/syscall.out"
  cmp "$TMP_DIR/big.bin" "$TMP_DIR/syscall.out"
  ./copybench sendfile 65536 "$TMP_DIR/big.bin" "$TMP_DIR/sendfile.out"
  cmp "$TMP_DIR/big.bin" "$TMP_DIR/sendfile.out"
done
strace -f -e trace=read,write -o results/trace_syscall_4096.txt ./copybench syscall 4096 "$TMP_DIR/big.bin" "$TMP_DIR/trace.out"
cmp "$TMP_DIR/big.bin" "$TMP_DIR/trace.out"
