#!/bin/sh
set -eu
TESTS=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
ROOT=$(CDPATH= cd -- "$TESTS/.." && pwd)
CC=${CC:-cc}
OUT=${TMPDIR:-/tmp}/adln-illumos-pci-adapter-test.$$
trap 'rm -f "$OUT"' EXIT HUP INT TERM
"$CC" -std=c99 -Wall -Wextra -Werror -pedantic -O2 \
    -I"$TESTS/fixtures/adln-lkpi" -I"$ROOT/memory" \
    "$ROOT/memory/adln_stolen_memory.c" \
    "$ROOT/memory/adln_illumos_pci_config_adapter.c" \
    "$TESTS/adln_illumos_pci_config_adapter_test.c" -o "$OUT"
"$OUT"
