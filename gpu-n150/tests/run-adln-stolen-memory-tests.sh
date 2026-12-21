#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
CC=cc
OUT=/tmp/adln-stolen-memory-test.$$
trap 'rm -f "$OUT"' EXIT HUP INT TERM
"$CC" -std=c99 -Wall -Wextra -Werror -pedantic -O2 \
    -I"$ROOT/memory" "$ROOT/memory/adln_stolen_memory.c" \
    "$ROOT/tests/adln_stolen_memory_test.c" -o "$OUT"
"$OUT"
