#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
MANIFEST="$ROOT/PACKAGE.SHA256"
[ -s "$MANIFEST" ] || { echo "missing PACKAGE.SHA256" >&2; exit 1; }
while read -r expected relpath; do
    [ -n "$expected" ] || continue
    actual=$(/usr/bin/digest -a sha256 "$ROOT/$relpath")
    [ "$actual" = "$expected" ] || { echo "checksum mismatch: $relpath" >&2; exit 1; }
done < "$MANIFEST"
for mod in i2cnex intel_lpss_i2c tp_iichid; do
    file="$ROOT/kernel/drv/amd64/$mod"
    [ -s "$file" ] || { echo "missing module $file" >&2; exit 1; }
    /usr/bin/elfdump -e "$file" > "$ROOT/.verify-$mod-elf.txt"
    /usr/bin/elfdump -c "$file" > "$ROOT/.verify-$mod-ctf.txt"
    /usr/bin/elfdump -s "$file" > "$ROOT/.verify-$mod-symbols.txt"
    grep -Eq 'ELFCLASS64|ELF 64-bit' "$ROOT/.verify-$mod-elf.txt"
    grep -Eq 'EM_AMD64|AMD64' "$ROOT/.verify-$mod-elf.txt"
    grep -Fq '.SUNW_ctf' "$ROOT/.verify-$mod-ctf.txt"
    for symbol in _init _fini _info; do grep -Fq "$symbol" "$ROOT/.verify-$mod-symbols.txt"; done
done
echo "PACKAGE_VERIFY=PASS"
