#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
TMP=${TMPDIR:-/tmp}/adln-busmaster-owner-test.$$
trap 'rm -f "$TMP"' EXIT HUP INT TERM
${CC:-cc} -std=c99 -Wall -Wextra -Werror -pedantic -fsanitize=undefined \
    -I"$ROOT/memory" \
    "$ROOT/memory/adln_busmaster_owner.c" \
    "$ROOT/tests/adln_busmaster_owner_test.c" -o "$TMP"
"$TMP"
