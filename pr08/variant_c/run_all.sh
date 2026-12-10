#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
make clean all
for m in naive ordered trylock waiter; do
  ./philosophers "$m" 10
done
