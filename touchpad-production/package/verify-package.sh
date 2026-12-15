#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
MANIFEST="$ROOT/PACKAGE.SHA256"
IDENTITY="$ROOT/BUILD-IDENTITY.txt"
fail() { echo "CHUWI package verification: $*" >&2; exit 1; }
[ -s "$MANIFEST" ] || fail "missing PACKAGE.SHA256"
[ -s "$IDENTITY" ] || fail "missing BUILD-IDENTITY.txt"
EXPECTED_COMMIT="c893fd03ad8b8be59f62b9f3a1573835ff5b1b67"
EXPECTED_TREE="9d4100ed5e07833d4ccabb21341749c11dbfb6ee"
EXPECTED_VERSION="illumos-c893fd03ad8b8be59f62b9f3a1573835ff5b1b67"
grep -Fqx "ILLUMOS_COMMIT=$EXPECTED_COMMIT" "$IDENTITY" || fail "wrong kernel commit in package identity"
grep -Fqx "ILLUMOS_TREE=$EXPECTED_TREE" "$IDENTITY" || fail "wrong kernel tree in package identity"
grep -Fqx "KERNEL_UNAME_VERSION=$EXPECTED_VERSION" "$IDENTITY" || fail "wrong kernel uname identity in package"
grep -Fqx 'WORKFLOW_ID=BUILD68-CANDIDATE-OPENINDIANA' "$IDENTITY" || fail "wrong production workflow identity"
grep -Fqx 'PATCH_SERIES_COUNT=31' "$IDENTITY" || fail "wrong canonical patch count"
grep -Fqx 'PATCH_0025_SHA256=e0f9ccd8277df8a1afdf11cc8392e70e9ed8f94e0a3ab6c696d9e7acf6072c9d' "$IDENTITY" || fail "wrong PATCH 0025 SHA"
grep -Fqx 'PATCH_0026_SHA256=6a56e86d0b22f11bc698daf853e27ce71a81709bab1553e226e7b5926e0e1502' "$IDENTITY" || fail "wrong PATCH 0026 SHA"
grep -Fqx 'PATCH_0027_SHA256=4a51288d3b034e62dafe6e911f1d68a88ecb37dee1b4483f5d61081fbb5395fd' "$IDENTITY" || fail "wrong PATCH 0027 SHA"
grep -Fqx 'PATCH_0028_SHA256=314585b66d59cfa57e90b1dab6d8622326e74019379a9aeada9e5ea03eaa4358' "$IDENTITY" || fail "wrong PATCH 0028 SHA"
grep -Fqx 'PATCH_0029_SHA256=3e6639c608d9157f9f20474e8aefe465c0cf0cab711b02e716405615510a24da' "$IDENTITY" || fail "wrong PATCH 0029 SHA"
grep -Fqx 'PATCH_0030_SHA256=fa01dd4c18424c318aac91b655b099fa7817e392608455609c0eef4ad8b23348' "$IDENTITY" || fail "wrong PATCH 0030 SHA"
grep -Fqx 'PATCH_0031_SHA256=4e0d8ee46470b41a5102cb728ddfe9c593cd13628a4993088efd0ca46287376b' "$IDENTITY" || fail "wrong PATCH 0031 SHA"
grep -Fqx 'PATCH_MANIFEST_SHA256=80d97c9cc5406e0111f15a1063afc709423e64ab64b7f11a43ce66342603aaf7' "$IDENTITY" || fail "wrong canonical manifest SHA"
grep -Eq '^REPOSITORY_COMMIT=[0-9a-f]{40}$' "$IDENTITY" || fail "missing repository commit SHA"
grep -Eq '^PRODUCTION_RUN_ID=[0-9]+$' "$IDENTITY" || fail "missing production run ID"

# Verify every packaged file and reject unsafe relative paths or symlinks.
count=0
while read -r expected relpath; do
    [ -n "$expected" ] || continue
    case "$relpath" in
        /*|..|../*|*/../*|*/..|./*|*/./*) fail "unsafe manifest path: $relpath" ;;
    esac
    file="$ROOT/$relpath"
    [ -f "$file" ] || fail "manifest file missing: $relpath"
    [ ! -L "$file" ] || fail "manifest path is a symlink: $relpath"
    actual=$(/usr/bin/digest -a sha256 "$file")
    [ "$actual" = "$expected" ] || fail "checksum mismatch: $relpath"
    count=$((count + 1))
done < "$MANIFEST"
[ "$count" -ge 10 ] || fail "unexpectedly short package manifest ($count entries)"

# The current runtime kernel is checked by install.sh. This verifier is also
# run on a disposable build VM, which may itself boot a different kernel.
# The package's target kernel identity is checked above in BUILD-IDENTITY.txt.

TMPBASE=${TMPDIR:-/tmp}
VERIFY_TMP="$TMPBASE/chuwi-touchpad-package-verify.$$"
(umask 077 && mkdir "$VERIFY_TMP") || fail "cannot create verification workspace"
cleanup() { rm -rf "$VERIFY_TMP"; }
trap cleanup 0 HUP INT TERM

for mod in i2cnex intel_lpss_i2c tp_iichid; do
    file="$ROOT/kernel/drv/amd64/$mod"
    [ -s "$file" ] || fail "missing kernel module: $mod"
    /usr/bin/elfdump -e "$file" > "$VERIFY_TMP/$mod.elf"
    /usr/bin/elfdump -c "$file" > "$VERIFY_TMP/$mod.sections"
    /usr/bin/elfdump -s "$file" > "$VERIFY_TMP/$mod.symbols"
    /usr/bin/elfdump -d "$file" > "$VERIFY_TMP/$mod.dependencies"
    grep -Eiq 'ELFCLASS64|ELF64|ELF 64-bit' "$VERIFY_TMP/$mod.elf" || fail "$mod is not ELF64"
    grep -Eiq 'EM_AMD64|AMD64|x86-64' "$VERIFY_TMP/$mod.elf" || fail "$mod is not AMD64"
    grep -Eiq 'e_type:.*ET_REL|Type:.*REL' "$VERIFY_TMP/$mod.elf" || fail "$mod is not ET_REL"
    grep -Eiq 'ei_osabi:.*ELFOSABI_SOLARIS|OS ABI:.*Solaris' "$VERIFY_TMP/$mod.elf" || fail "$mod does not use Solaris OSABI"
    grep -Fq '.SUNW_ctf' "$VERIFY_TMP/$mod.sections" || fail "$mod lacks .SUNW_ctf"
    for symbol in _init _fini _info; do
        grep -Fq "$symbol" "$VERIFY_TMP/$mod.symbols" || fail "$mod lacks $symbol"
    done
    CTFDUMP_TOOL=${CTFDUMP:-}
    if [ -z "$CTFDUMP_TOOL" ]; then
        CTFDUMP_TOOL=$(command -v ctfdump 2>/dev/null || :)
    fi
    if [ -n "$CTFDUMP_TOOL" ] && [ -x "$CTFDUMP_TOOL" ]; then
        "$CTFDUMP_TOOL" -h "$file" > "$VERIFY_TMP/$mod.ctf-header"
        "$CTFDUMP_TOOL" -t "$file" > "$VERIFY_TMP/$mod.ctf-types"
        [ -s "$VERIFY_TMP/$mod.ctf-header" ] || fail "$mod CTF header is empty"
        [ -s "$VERIFY_TMP/$mod.ctf-types" ] || fail "$mod CTF type table is empty"
    fi
done

grep -Fq 'i2cnex' "$VERIFY_TMP/tp_iichid.dependencies" || fail "tp_iichid dependency on i2cnex missing"
grep -Fq 'i2cnex' "$VERIFY_TMP/intel_lpss_i2c.dependencies" || fail "intel_lpss_i2c dependency on i2cnex missing"
grep -Fq 'acpica' "$VERIFY_TMP/intel_lpss_i2c.dependencies" || fail "intel_lpss_i2c dependency on acpica missing"

# Tagged API must be defined by i2cnex and imported by the HID consumer.
python3 - "$VERIFY_TMP/i2cnex.symbols" "$VERIFY_TMP/tp_iichid.symbols" <<'PY'
import re, sys
name = "i2c_client_transfer_tagged"
def rows(path):
    with open(path, encoding="utf-8", errors="replace") as stream:
        return [line for line in stream if name in line]
def defined_global(line):
    up = line.upper()
    return re.search(r"\b(?:GLOBAL|GLOB)\b", up) is not None and not re.search(r"\b(?:UNDEF|UND)\b", up)
def undefined_global(line):
    up = line.upper()
    return re.search(r"\b(?:GLOBAL|GLOB)\b", up) is not None and bool(re.search(r"\b(?:UNDEF|UND)\b", up))
if not any(defined_global(x) for x in rows(sys.argv[1])):
    raise SystemExit("i2cnex does not define the tagged API as a GLOBAL symbol")
if not any(undefined_global(x) for x in rows(sys.argv[2])):
    raise SystemExit("tp_iichid does not import the tagged API")
print("TAGGED_API_ELF_LINK_VISIBILITY=PASS")
PY

CONF="$ROOT/kernel/drv/intel_lpss_i2c.conf"
[ -s "$CONF" ] || fail "missing controller alias config"
grep -Fq 'vendor-id=0x8086 device-id=0x54eb' "$CONF" || fail "PCI 8086:54EB alias missing"
[ -s "$ROOT/tp_iichid.dacf" ] || fail "missing tp_iichid DACF rules"
grep -Fq 'driver-minorname="tp_iichid:mouse" consconfig_dacf:ms_config post-attach -' "$ROOT/tp_iichid.dacf" || fail "DACF post-attach rule missing"
grep -Fq 'driver-minorname="tp_iichid:mouse" consconfig_dacf:ms_config pre-detach -' "$ROOT/tp_iichid.dacf" || fail "DACF pre-detach rule missing"
[ -s "$ROOT/package-manifest.p5m" ] || fail "missing IPS package manifest metadata"
echo "PACKAGE_FILES_VERIFIED=$count"
echo "PACKAGE_KERNEL_IDENTITY=PASS"
echo "PACKAGE_ELF_CTF_DEPENDENCIES=PASS"
echo "PACKAGE_VERIFY=PASS"
