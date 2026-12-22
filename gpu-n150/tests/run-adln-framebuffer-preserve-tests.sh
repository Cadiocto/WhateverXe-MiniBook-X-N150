#!/bin/sh
set -eu
TESTS=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
ROOT=$(CDPATH= cd -- "$TESTS/.." && pwd)
MEMORY="$ROOT/memory"
TMP=${TMPDIR:-/tmp}/adln-framebuffer-preserve.$$
trap 'rm -f "$TMP"' EXIT HUP INT TERM
CC=${CC:-cc}
CFLAGS="-std=c99 -Wall -Wextra -Werror -pedantic"
if [ "${SANITIZE:-}" = undefined ]; then
    CFLAGS="$CFLAGS -O1 -g -fsanitize=undefined -fno-sanitize-recover=all"
else
    CFLAGS="$CFLAGS -O2"
fi
# Intentional word splitting for compiler flags.
# shellcheck disable=SC2086
$CC $CFLAGS -I"$MEMORY" "$MEMORY/adln_stolen_memory.c" \
    "$MEMORY/adln_framebuffer_preserve.c" \
    "$TESTS/adln_framebuffer_preserve_test.c" -o "$TMP"
"$TMP"
