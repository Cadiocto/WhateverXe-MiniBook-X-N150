#!/bin/bash
# Keep the TL08 stop scenarios byte-for-byte, adding only the missing
# DDI entry. No pending vgatext child exists in this fixture.
set -euo pipefail
v=$(dirname "$(realpath "$0")")
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
mkdir "$out/tl08"
ln -s "$v/../../tl07" "$out/tl07"
cp -R "$v/../../tl08/stop" "$out/tl08/"
cat "$v/absent.c" >> "$out/tl08/stop/pci.c"
bash "$out/tl08/stop/check.sh" "$@"
