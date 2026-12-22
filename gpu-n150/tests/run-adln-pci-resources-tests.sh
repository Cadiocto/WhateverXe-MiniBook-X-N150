#!/bin/sh
set -eu
TESTS=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
ROOT=$(CDPATH= cd -- "$TESTS/.." && pwd)
MEMORY="$ROOT/memory"
TMP=${TMPDIR:-/tmp}/adln-pci-resources.$$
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
$CC $CFLAGS -I"$MEMORY" "$MEMORY/adln_pci_resources.c" \
    "$TESTS/adln_pci_resources_test.c" -o "$TMP"
"$TMP"
