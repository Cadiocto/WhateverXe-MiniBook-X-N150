#!/bin/sh
set -eu
tests=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
m=$(CDPATH= cd -- "$tests/../memory" && pwd)
tmp=$(mktemp -d "${TMPDIR:-/tmp}/adln-pa.XXXXXXXX")
trap 'rm -f "$tmp/run"; rmdir "$tmp"' EXIT
"${CC:-cc}" -std=c99 -O2 -Wall -Wextra -Werror -pedantic \
    -I"$tests/fixtures/adln-lkpi" -I"$m" \
    "$m/adln_stolen_memory.c" "$m/adln_illumos_pci_config_adapter.c" \
    "$m/adln_amd64_pa.c" "$m/adln_bar_inventory.c" \
    "$tests/adln_amd64_pa_test.c" -o "$tmp/run"
"$tmp/run"
