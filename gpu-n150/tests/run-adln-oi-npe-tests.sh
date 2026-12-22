#!/bin/sh
set -eu
tests=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
m=${ADLN_MEMORY:-"$tests/../memory"}
tmp=$(mktemp -d "${TMPDIR:-/tmp}/adln-npe.XXXXXXXX")
trap 'rm -f "$tmp/run"; rmdir "$tmp"' EXIT
set -- -std=c99 -Wall -Wextra -Werror -pedantic
case "${SANITIZE:-}" in
    undefined) set -- "$@" -O1 -g -fsanitize=undefined -fno-sanitize-recover=all ;;
    '') set -- "$@" -O2 ;;
    *) exit 2 ;;
esac
"${CC:-cc}" "$@" -I"$m" "$m/adln_pci_resources.c" "$m/adln_pci_ranges.c" \
    "$tests/adln_oi_npe_test.c" -o "$tmp/run"
"$tmp/run"
