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
    grep -Eiq 'e_type:.*ET_REL|Type:.*REL' "$ROOT/.verify-$mod-elf.txt"
    grep -Eiq 'ei_osabi:.*ELFOSABI_SOLARIS|OS ABI:.*Solaris' "$ROOT/.verify-$mod-elf.txt"
    grep -Fq '.SUNW_ctf' "$ROOT/.verify-$mod-ctf.txt"
    # Deep CTF decoding is performed by production build with target-built ctfdump.
    # On a normal laptop install, require .SUNW_ctf above without requiring build tools.
    CTFDUMP_TOOL="${CTFDUMP:-}"
    if [ -z "$CTFDUMP_TOOL" ]; then
        CTFDUMP_TOOL=$(command -v ctfdump 2>/dev/null || true)
    fi
    if [ -n "$CTFDUMP_TOOL" ] && [ -x "$CTFDUMP_TOOL" ]; then
        "$CTFDUMP_TOOL" -h "$file" > "$ROOT/.verify-$mod-ctf-header.txt"
        "$CTFDUMP_TOOL" -t "$file" > "$ROOT/.verify-$mod-ctf-types.txt"
        test -s "$ROOT/.verify-$mod-ctf-header.txt"
        test -s "$ROOT/.verify-$mod-ctf-types.txt"
    fi
    for symbol in _init _fini _info; do grep -Fq "$symbol" "$ROOT/.verify-$mod-symbols.txt"; done
done
CONF="$ROOT/kernel/drv/intel_lpss_i2c.conf"
[ -s "$CONF" ] || { echo "missing controller alias config" >&2; exit 1; }
grep -Fq 'vendor-id=0x8086 device-id=0x54eb' "$CONF"
[ -s "$ROOT/tp_iichid.dacf" ] || { echo "missing tp_iichid DACF rules" >&2; exit 1; }
grep -Fq 'driver-minorname="tp_iichid:mouse" consconfig_dacf:ms_config post-attach -' "$ROOT/tp_iichid.dacf"
grep -Fq 'driver-minorname="tp_iichid:mouse" consconfig_dacf:ms_config pre-detach -' "$ROOT/tp_iichid.dacf"
[ -s "$ROOT/package-manifest.p5m" ] || { echo "missing IPS package manifest" >&2; exit 1; }
echo "PACKAGE_VERIFY=PASS"
