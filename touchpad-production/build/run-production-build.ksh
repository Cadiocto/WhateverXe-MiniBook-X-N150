#!/bin/ksh93
set -eu

LOGDIR="$GITHUB_WORKSPACE/touchpad-production-logs"
SOURCE_ARCHIVE="$GITHUB_WORKSPACE/touchpad-production-preflight/illumos-gate-production.tar"
SOURCE_ARCHIVE_SHA="$LOGDIR/guest-source-archive.sha256"
LOCAL_BUILD_ROOT="/var/tmp/chuwi-touchpad-${GITHUB_RUN_ID}"
TARGET="$LOCAL_BUILD_ROOT/illumos-gate"
GUEST_HARVEST="$LOGDIR/guest-harvest"
PRODUCTION_ROOT="$GITHUB_WORKSPACE/touchpad-production"
mkdir -p "$LOGDIR"

production_harvest_guest_target()
{
    _production_harvest_rc=$?
    trap - EXIT
    set +e
    mkdir -p "$GUEST_HARVEST"
    {
        echo "HARVEST_RUN_ID=${GITHUB_RUN_ID:-unknown}"
        echo "GUEST_LOCAL_TARGET_PATH=$TARGET"
        if [ -d "$TARGET/log" ]; then
            find "$TARGET/log" -maxdepth 6 -type f -print \
                > "$GUEST_HARVEST/target-log-file-list.txt"
            echo "TARGET_LOG_HARVEST=PASS"
        else
            echo "TARGET_LOG_HARVEST=MISSING"
        fi
        _production_harvest_proto="$TARGET/proto/root_i386/kernel/drv/amd64"
        for _production_harvest_module in i2cnex intel_lpss_i2c tp_iichid; do
            if [ -s "$_production_harvest_proto/$_production_harvest_module" ]; then
                cp -p "$_production_harvest_proto/$_production_harvest_module" \
                    "$GUEST_HARVEST/$_production_harvest_module.partial"
                digest -a sha256 "$GUEST_HARVEST/$_production_harvest_module.partial" \
                    >> "$GUEST_HARVEST/partial-module-sha256.txt"
                echo "PARTIAL_MODULE_PRESENT=$_production_harvest_module"
            else
                echo "PARTIAL_MODULE_NOT_PRESENT=$_production_harvest_module"
            fi
        done
        echo "BUILD_SCRIPT_EXIT_CODE=$_production_harvest_rc"
    } > "$GUEST_HARVEST/harvest-summary.txt" 2>&1
    exit "$_production_harvest_rc"
}
trap 'production_harvest_guest_target' EXIT

: "${GITHUB_RUN_ID:?GITHUB_RUN_ID is required for a release build identity}"
: "${GITHUB_SHA:?GITHUB_SHA is required for a release build identity}"

# The host preflight performs the one canonical 0001..0031 replay.
# It packages that exact patched tree as one sequential archive transfer.
# All clobber/build I/O then runs on guest-local /var/tmp, never against
# the source tree mounted over SSHFS.
test -s "$SOURCE_ARCHIVE"
test -s "$SOURCE_ARCHIVE_SHA"
if [ -e "$LOCAL_BUILD_ROOT" ]; then
    echo "GUEST_LOCAL_BUILD_ROOT_ALREADY_EXISTS=$LOCAL_BUILD_ROOT" \
        > "$LOGDIR/guest-local-source-status.txt"
    exit 1
fi
mkdir -p "$LOCAL_BUILD_ROOT"
{
    echo "GUEST_LOCAL_BUILD_ROOT=$LOCAL_BUILD_ROOT"
    echo "GUEST_WORKSPACE_FILESYSTEM:"
    df -k "$GITHUB_WORKSPACE"
    echo "GUEST_LOCAL_BUILD_FILESYSTEM:"
    df -k "$LOCAL_BUILD_ROOT"
} > "$LOGDIR/guest-local-disk-before.txt" 2>&1
python3 - "$SOURCE_ARCHIVE" "$SOURCE_ARCHIVE_SHA" <<'PYHASH' \
    > "$LOGDIR/guest-local-source-archive-check.txt"
from pathlib import Path
import hashlib, sys
archive = Path(sys.argv[1])
expected = Path(sys.argv[2]).read_text(encoding="utf-8").split()[0]
digest = hashlib.sha256()
with archive.open("rb") as stream:
    for block in iter(lambda: stream.read(1024 * 1024), b""):
        digest.update(block)
actual = digest.hexdigest()
if actual != expected:
    raise SystemExit(f"SOURCE_ARCHIVE_SHA256_MISMATCH expected={expected} actual={actual}")
print(f"GUEST_SOURCE_ARCHIVE_SHA256=PASS {actual}")
PYHASH
tar -xf "$SOURCE_ARCHIVE" -C "$LOCAL_BUILD_ROOT"
test -d "$TARGET/.git"
{
    echo "GUEST_LOCAL_SOURCE_COPY=PASS"
    echo "TARGET=$TARGET"
    df -k "$LOCAL_BUILD_ROOT"
} > "$LOGDIR/guest-local-source-status.txt" 2>&1

# Trust only this exact local checkout path; never grant trust to all repos.

# The local extracted checkout is root-owned inside the guest, while the
# source archive and append-only evidence remain on the shared workspace.
{
    echo "guest-id=$(id)"
    echo "guest-groups=$(id -Gn)"
    echo "target-path=$TARGET"
    echo "target-owner=$(ls -ldn "$TARGET")"
    echo "target-git-owner=$(ls -ldn "$TARGET/.git")"
} > "$LOGDIR/git-ownership-diagnostics.txt"
if git config --global --get-all safe.directory | grep -Fxq "$TARGET"; then
    :
else
    git config --global --add safe.directory "$TARGET"
fi
git config --global --get-all safe.directory \
    > "$LOGDIR/git-safe-directory.txt"
grep -Fxq "$TARGET" "$LOGDIR/git-safe-directory.txt"
if grep -Fxq '*' "$LOGDIR/git-safe-directory.txt"; then
    echo "UNSAFE_GIT_SAFE_DIRECTORY_WILDCARD=FAIL" \
        > "$LOGDIR/git-safe-directory-status.txt"
    exit 1
fi
echo "GIT_SAFE_DIRECTORY_EXACT_PATH=PASS" \
    > "$LOGDIR/git-safe-directory-status.txt"

# Persist target identity before the first build operation.
GIT_HEAD=$(git -C "$TARGET" rev-parse HEAD)
GIT_TREE=$(git -C "$TARGET" rev-parse 'HEAD^{tree}')
GIT_SHALLOW=$(git -C "$TARGET" rev-parse --is-shallow-repository)
GIT_STATUS=$(git -C "$TARGET" status --short)
{
    echo "HEAD=$GIT_HEAD"
    echo "TREE=$GIT_TREE"
    echo "SHALLOW=$GIT_SHALLOW"
    echo "STATUS=$GIT_STATUS"
} > "$LOGDIR/git-target-identity.txt"
test "$GIT_HEAD" = "c893fd03ad8b8be59f62b9f3a1573835ff5b1b67"
test "$GIT_TREE" = "9d4100ed5e07833d4ccabb21341749c11dbfb6ee"
test "$GIT_SHALLOW" = "false"
PATCH_LOG="$LOGDIR/04-exact-target-replay-0001-0031.patch-application.log"
test -s "$PATCH_LOG"
grep -Fq 'PATCH_SERIES_COUNT=31' "$PATCH_LOG"
grep -Fq 'PATCH_SERIES_REPLAY=PASS' "$PATCH_LOG"
test "$(grep -c '^PASS [0-9][0-9][0-9][0-9]/' "$PATCH_LOG")" -eq 31
python3 "$PRODUCTION_ROOT/build/apply-patch-series.py" validate "$PRODUCTION_ROOT" \
    > "$LOGDIR/guest-final-manifest-validation.stdout" \
    2> "$LOGDIR/guest-final-manifest-validation.stderr"
{
    echo "PATCH_SERIES_COUNT=31"
    echo "PATCH_0025_SHA256=$(digest -a sha256 "$PRODUCTION_ROOT/patches/0025-designware-256-limit-and-execution-diagnostics.patch")"
    echo "PATCH_0026_SHA256=$(digest -a sha256 "$PRODUCTION_ROOT/patches/0026-designware-long-read-single-transaction.patch")"
    echo "PATCH_0027_SHA256=$(digest -a sha256 "$PRODUCTION_ROOT/patches/0027-designware-rxflr-snapshot-accounting.patch")"
    echo "PATCH_0028_SHA256=$(digest -a sha256 "$PRODUCTION_ROOT/patches/0028-designware-stop-recovery-and-post-error-transaction.patch")"
    echo "PATCH_0029_SHA256=$(digest -a sha256 "$PRODUCTION_ROOT/patches/0029-designware-interrupt-lifecycle-and-runtime-diagnostics.patch")"
    echo "PATCH_0030_SHA256=$(digest -a sha256 "$PRODUCTION_ROOT/patches/0030-start-det-forensic-snapshots.patch")"
    echo "PATCH_0031_SHA256=$(digest -a sha256 "$PRODUCTION_ROOT/patches/0031-lpss-recovery-request-id-buildfix.patch")"
    echo "PATCH_MANIFEST_SHA256=$(digest -a sha256 "$PRODUCTION_ROOT/patches/SHA256SUMS-PATCH-SERIES-0001-0031.txt")"
    echo "PATCH_MANIFEST_RESULT=PASS"
} > "$LOGDIR/patch-manifest-status.txt"
python3 "$PRODUCTION_ROOT/build/fix-illumos-kernel-compile.py" \
    "$TARGET" "$PRODUCTION_ROOT/driver" "$LOGDIR/compile-compat-fixes.txt" \
    > "$LOGDIR/source-compatibility.stdout" \
    2> "$LOGDIR/source-compatibility.stderr"
grep -Fq 'SOURCE_COMPAT_MUTATIONS=0' "$LOGDIR/source-compatibility.stdout"
git -C "$TARGET" diff --check
echo "ILLUMOS_COMMIT=$(git -C "$TARGET" rev-parse HEAD)" > "$LOGDIR/source-identity-guest.txt"
echo "ILLUMOS_TREE=$(git -C "$TARGET" rev-parse 'HEAD^{tree}')" >> "$LOGDIR/source-identity-guest.txt"
echo "PATCH_SERIES_COUNT=31" >> "$LOGDIR/source-identity-guest.txt"
echo "PATCH_SERIES_REPLAY=PASS" >> "$LOGDIR/source-identity-guest.txt"
: > "$LOGDIR/patch-application-guest-reuse.txt"
cat "$PATCH_LOG" > "$LOGDIR/patch-application-guest-reuse.txt"

OVERLAY="$GITHUB_WORKSPACE/touchpad-production/driver"
DRIVER="$TARGET/usr/src/uts/intel/tp_iichid"
for name in tp_iichid.c tp_iichid_input.c tp_iichid_input.h tp_hid_layout.c tp_hid_layout.h tp_hid_field.c tp_hid_field.h tp_hmt_core.c tp_hmt_core.h tp_pointer_core.c tp_pointer_core.h tp_vuid_map.c tp_vuid_map.h tp_ihid_wire.c tp_ihid_wire.h tp_ihid_illumos_adapter.c tp_ihid_illumos_adapter.h Makefile; do
    cmp "$OVERLAY/$name" "$DRIVER/$name"
done
test "$(grep -c '^[[:space:]]*tp_iichid_find_wqueue_locked(queue_t \*wq)$' "$DRIVER/tp_iichid.c")" -eq 1
python3 - "$TARGET/usr/src/uts/common/Makefile.files" <<'PY'
import re, sys
lines = open(sys.argv[1]).read().splitlines()
start = next((i for i, line in enumerate(lines)
    if re.match(r"^TP_IICHID_OBJS\s*\+=", line)), None)
assert start is not None, "TP_IICHID_OBJS assignment missing"
continued = [lines[start]]
while continued[-1].rstrip().endswith("\\"):
    start += 1
    assert start < len(lines), "unterminated TP_IICHID_OBJS continuation"
    continued.append(lines[start])
names = re.findall(r"\b[a-zA-Z0-9_]+\.o\b", " ".join(continued))
expected = ["tp_iichid.o", "tp_ihid_wire.o", "tp_ihid_illumos_adapter.o",
    "tp_hid_layout.o", "tp_hid_field.o", "tp_hmt_core.o",
    "tp_pointer_core.o", "tp_iichid_input.o", "tp_vuid_map.o"]
assert names == expected, (names, expected)
print("TP_IICHID_OBJECT_LIST=PASS (" + str(len(names)) + ")")
PY

DACF="$TARGET/usr/src/uts/intel/os/dacf.conf"
test "$(grep -Fxc 'driver-minorname="tp_iichid:mouse" consconfig_dacf:ms_config post-attach -' "$DACF")" -eq 1
test "$(grep -Fxc 'driver-minorname="tp_iichid:mouse" consconfig_dacf:ms_config pre-detach -' "$DACF")" -eq 1
test -s "$TARGET/usr/src/uts/intel/intel_lpss_i2c/intel_lpss_i2c.conf"
grep -Fq 'vendor-id=0x8086 device-id=0x54eb' "$TARGET/usr/src/uts/intel/intel_lpss_i2c/intel_lpss_i2c.conf"
grep -Fq 'name="intel_lpss_i2c" parent="pci" vendor-id=0x8086 device-id=0x54eb' "$TARGET/usr/src/uts/intel/intel_lpss_i2c/intel_lpss_i2c.conf"
test -s "$TARGET/usr/src/uts/common/io/i2c/nexus/i2cnex_firmware.c"
PKGMANIFEST="$TARGET/usr/src/pkg/manifests/system-i2c.p5m"
grep -Fq 'usr/include/sys/i2c/firmware.h' "$PKGMANIFEST"
echo "I2C_FIRMWARE_HEADER_PACKAGE_MANIFEST=PASS" > "$LOGDIR/i2c-firmware-header-manifest-status.txt"
test -x /usr/bin/pkgfmt
# Validate formatting on a copy: host/guest checks must not edit the exact
# replayed kernel source tree after PATCH 0001..0031 have been applied.
PKGMANIFEST_CHECK="$LOGDIR/system-i2c.p5m.pkgfmt-check"
cp -p "$PKGMANIFEST" "$PKGMANIFEST_CHECK"
cp -p "$PKGMANIFEST_CHECK" "$LOGDIR/system-i2c.p5m.pre-pkgfmt"
PKGFMT_OUTPUT=v2 /usr/bin/pkgfmt "$PKGMANIFEST_CHECK"
PKGFMT_OUTPUT=v2 /usr/bin/pkgfmt -c "$PKGMANIFEST_CHECK"
if diff -u "$LOGDIR/system-i2c.p5m.pre-pkgfmt" "$PKGMANIFEST_CHECK" > "$LOGDIR/system-i2c.p5m.pkgfmt.diff"; then
    echo "PKGFMT_CHANGED=NO" > "$LOGDIR/pkgfmt-status.txt"
else
    diff_rc=$?
    if [ "$diff_rc" -ne 1 ]; then
        exit "$diff_rc"
    fi
    echo "PKGFMT_CHANGED=YES" > "$LOGDIR/pkgfmt-status.txt"
fi
grep -Fxq "PKGFMT_CHANGED=NO" "$LOGDIR/pkgfmt-status.txt"
echo "PKGFMT_SYSTEM_I2C=PASS" >> "$LOGDIR/pkgfmt-status.txt"
digest -a sha256 "$PKGMANIFEST_CHECK" > "$LOGDIR/system-i2c.p5m.sha256"
git -C "$TARGET" status --short > "$LOGDIR/target-changed-paths.txt"
git -C "$TARGET" diff --stat > "$LOGDIR/target-diff-stat.txt"
git -C "$TARGET" diff --check
echo "EXACT_TARGET_PATCH_CHAIN=PASS" > "$LOGDIR/target-integration-status.txt"

cd "$TARGET/usr/src"
export CODEMGR_WS="$TARGET"
export GATE="$CODEMGR_WS"
export PATH="/opt/onbld/bin:/usr/bin:/usr/sbin:/usr/gnu/bin"
# Use the OpenIndiana 202610 build host's supported toolchain and Perl.
# The bundled /opt/onbld is the bootstrap toolset; do not recursively rebuild
# onbld/smatch from this target tree in the driver build job.
sed \
    -e "s|^export NIGHTLY_OPTIONS=.*|export NIGHTLY_OPTIONS='-FnD'|" \
    -e 's|^export ENABLE_SMATCH=1$|export ENABLE_SMATCH=0|' \
    -e 's|^export SHADOW_CCS=.*$|export SHADOW_CCS=|' \
    -e 's|^export SHADOW_CCCS=.*$|export SHADOW_CCCS=|' \
    tools/env/illumos.sh > /tmp/chuwi-touchpad-illumos.env
grep -Fq "export NIGHTLY_OPTIONS='-FnD'" /tmp/chuwi-touchpad-illumos.env
grep -Fq 'export ENABLE_SMATCH=0' /tmp/chuwi-touchpad-illumos.env
grep -Fq 'export SHADOW_CCS=' /tmp/chuwi-touchpad-illumos.env
echo 'export VERSION=illumos-c893fd03ad8b8be59f62b9f3a1573835ff5b1b67' >> /tmp/chuwi-touchpad-illumos.env
echo 'export PERL_VERSION="5.42"' >> /tmp/chuwi-touchpad-illumos.env
echo 'export PERL_PKGVERS="-542"' >> /tmp/chuwi-touchpad-illumos.env
echo 'export PERL_VARIANT="-thread-multi"' >> /tmp/chuwi-touchpad-illumos.env
echo 'export BUILDPERL32="#"' >> /tmp/chuwi-touchpad-illumos.env
echo "export BUILDVERSION_EXEC='git describe --always --all --long --dirty'" >> /tmp/chuwi-touchpad-illumos.env
# Bound dmake concurrency for the 8-GiB OpenIndiana guest rather than
# inheriting the host's larger job count.
echo 'export DMAKE_MAX_JOBS=2' >> /tmp/chuwi-touchpad-illumos.env
grep -Fq 'export DMAKE_MAX_JOBS=2' /tmp/chuwi-touchpad-illumos.env
PERLROOT="/usr/perl5/5.42"
PERL_ARCH64=$("$PERLROOT/bin/perl" -MConfig -e 'print $Config{archname}')
test "$PERL_ARCH64" = "i86pc-solaris-thread-multi-64"
test -r "$PERLROOT/lib/$PERL_ARCH64/CORE/EXTERN.h"
{
    echo "NIGHTLY_OPTIONS=-FnD"
    echo "DMAKE_MAX_JOBS=2 (bounded for 8-GiB OpenIndiana guest)"
    echo "ENABLE_SMATCH=0"
    echo "SHADOW_CCS=disabled"
    echo "SHADOW_CCCS=disabled"
    echo "BUILD_TOOLS=/opt (preinstalled OpenIndiana build tools)"
    echo "PERL_VERSION=5.42"
    echo "PERL_PKGVERS=-542"
    echo "PERL_VARIANT=-thread-multi"
    echo "BUILDPERL32=disabled (32-bit Perl XS only)"
    echo "PERL_ARCH64=$PERL_ARCH64"
    echo "PERL_CORE_HEADER=$PERLROOT/lib/$PERL_ARCH64/CORE/EXTERN.h"
    echo "PERL_RUNTIME=$(/usr/bin/perl -e 'print $]')"
    echo "ONBLD_ROOT=/opt/onbld"
} > "$LOGDIR/build-environment.txt"

# Capture guest memory/swap state before starting the full illumos build.
{
    echo "GUEST_RESOURCE_SNAPSHOT_BEGIN"
    date -u
    prtconf
    swap -s
    vmstat 1 3
} > "$LOGDIR/guest-resource-before-nightly.txt" 2>&1

# Preserve nightly's real exit status and mirror its private build_noise file
# to the sshfs-shared evidence directory while the guest is still alive.
. "$GITHUB_WORKSPACE/touchpad-production/build/production-acceptance.ksh"
production_capture_nightly_live "$LOGDIR/nightly-console.log" \
    "$LOGDIR/nightly-build-noise.log" \
    "$LOGDIR/nightly-resource-watch.log" \
    "$TARGET/log/nightly.log" \
    "$LOGDIR/nightly-live.log" \
    ksh93 -x tools/scripts/nightly /tmp/chuwi-touchpad-illumos.env
nightly_rc=$PRODUCTION_NIGHTLY_RC
echo "$nightly_rc" > "$LOGDIR/nightly-exit-code.txt"
NIGHTLY_LOG="$CODEMGR_WS/log/nightly.log"
if [ -d "$CODEMGR_WS/log" ]; then
    find "$CODEMGR_WS/log" -maxdepth 6 -type f -print > "$LOGDIR/available-build-logs.txt"
else
    : > "$LOGDIR/available-build-logs.txt"
fi
if [ -s "$NIGHTLY_LOG" ]; then
    cp "$NIGHTLY_LOG" "$LOGDIR/nightly.log"
    echo "NIGHTLY_LOG_SOURCE=GUEST_BUILD_TREE" > "$LOGDIR/nightly-log-source.txt"
elif [ -s "$LOGDIR/nightly-live.log" ]; then
    cp "$LOGDIR/nightly-live.log" "$LOGDIR/nightly.log"
    echo "NIGHTLY_LOG_SOURCE=MIRRORED_SHARED_PROGRESS_LOG" > "$LOGDIR/nightly-log-source.txt"
else
    echo "NIGHTLY_LOG_MISSING=$NIGHTLY_LOG" > "$LOGDIR/nightly-log-missing.txt"
    echo "NIGHTLY_LOG_MIRROR_MISSING=$LOGDIR/nightly-live.log" >> "$LOGDIR/nightly-log-missing.txt"
    exit 1
fi
mkdir -p "$LOGDIR/nightly-artifacts"
python3 "$PRODUCTION_ROOT/build/normalize-build-logs.py" \
    "$CODEMGR_WS/log" "$LOGDIR/available-build-logs.txt" \
    "$LOGDIR/nightly-artifacts" "$LOGDIR/nightly-artifacts-path-map.csv"
python3 - "$LOGDIR/nightly.log" "$LOGDIR/touchpad-build-context.txt" "$LOGDIR/compiler-linker-errors.txt" <<'PYLOG'
import re, sys
source = open(sys.argv[1], encoding="utf-8", errors="replace").read().splitlines()
patterns = [
    (sys.argv[2], re.compile(r"tp_iichid|intel_lpss_i2c|i2cnex", re.I), 4, 8),
    (sys.argv[3], re.compile(r"error:|fatal error:|undefined symbol|cannot find|make: \*\*\*", re.I), 3, 6),
]
for destination, pattern, before, after in patterns:
    selected = set()
    for index, line in enumerate(source):
        if pattern.search(line):
            selected.update(range(max(0, index-before), min(len(source), index+after+1)))
    with open(destination, "w", encoding="utf-8") as output:
        for index in sorted(selected):
            output.write(f"{index+1}:{source[index]}\n")
PYLOG

if [ "$nightly_rc" -eq 0 ]; then
    echo "FULL_NIGHTLY=PASS" > "$LOGDIR/nightly-status.txt"
else
    echo "FULL_NIGHTLY=FAIL" > "$LOGDIR/nightly-status.txt"
    echo "nightly_exit_code=$nightly_rc" >> "$LOGDIR/nightly-status.txt"
    echo "::warning::The full illumos nightly returned $nightly_rc; checking whether all three requested kernel modules were nevertheless built and verified."
fi

PROTO="$CODEMGR_WS/proto/root_i386"
FIRMWARE_HEADER="$PROTO/usr/include/sys/i2c/firmware.h"
test -s "$FIRMWARE_HEADER"
cmp "$FIRMWARE_HEADER" "$TARGET/usr/src/uts/common/sys/i2c/firmware.h"
echo "I2C_FIRMWARE_HEADER_PROTO=PASS" > "$LOGDIR/i2c-firmware-header-proto-status.txt"
# illumos nightly builds its host-side CTF dumper in the onbld proto tree.
CTFDUMP="$CODEMGR_WS/usr/src/tools/proto/root_i386-nd/opt/onbld/bin/i386/ctfdump"
if [ ! -x "$CTFDUMP" ]; then
    if ! CTFDUMP=$(command -v ctfdump 2>/dev/null); then
        CTFDUMP=""
    fi
fi
if [ -z "$CTFDUMP" ] || [ ! -x "$CTFDUMP" ]; then
    echo "CTFDUMP_NOT_FOUND: expected target-built ctfdump under usr/src/tools/proto/root_i386-nd/opt/onbld/bin/i386" | tee "$LOGDIR/ctfdump-path.txt"
    exit 1
fi
echo "CTFDUMP=$CTFDUMP" > "$LOGDIR/ctfdump-path.txt"
export CTFDUMP
verify_module() {
    module="$1"
    path="$PROTO/kernel/drv/amd64/$module"

    if [ ! -s "$path" ]; then
        echo "MODULE_MISSING=$module path=$path" | tee -a "$LOGDIR/module-verification-errors.txt"
        return 1
    fi
    cp -p "$path" "$LOGDIR/$module.module"
    if ! /usr/bin/file "$path" > "$LOGDIR/$module-file.txt"; then
        echo "FILE_PROBE_FAILED=$module" | tee -a "$LOGDIR/module-verification-errors.txt"
        return 1
    fi
    if ! /usr/bin/elfdump -e "$path" > "$LOGDIR/$module-elf-header.txt"; then
        echo "ELFDUMP_HEADER_FAILED=$module" | tee -a "$LOGDIR/module-verification-errors.txt"
        return 1
    fi
    if ! /usr/bin/elfdump -c "$path" > "$LOGDIR/$module-elf-sections.txt"; then
        echo "ELFDUMP_SECTIONS_FAILED=$module" | tee -a "$LOGDIR/module-verification-errors.txt"
        return 1
    fi
    if ! /usr/bin/elfdump -s "$path" > "$LOGDIR/$module-elf-symbols.txt"; then
        echo "ELFDUMP_SYMBOLS_FAILED=$module" | tee -a "$LOGDIR/module-verification-errors.txt"
        return 1
    fi
    if ! /usr/bin/elfdump -d "$path" > "$LOGDIR/$module-elf-dependencies.txt"; then
        echo "ELFDUMP_DEPENDENCIES_FAILED=$module" | tee -a "$LOGDIR/module-verification-errors.txt"
        return 1
    fi
    if ! grep -Eiq 'ELFCLASS64|ELF64|ELF 64-bit' "$LOGDIR/$module-elf-header.txt"; then
        echo "ELFCLASS64_CHECK_FAILED=$module" | tee -a "$LOGDIR/module-verification-errors.txt"
        return 1
    fi
    if ! grep -Eiq 'EM_AMD64|AMD64|x86-64' "$LOGDIR/$module-elf-header.txt"; then
        echo "EM_AMD64_CHECK_FAILED=$module" | tee -a "$LOGDIR/module-verification-errors.txt"
        return 1
    fi
    if ! grep -Eiq 'e_type:.*ET_REL|Type:.*REL' "$LOGDIR/$module-elf-header.txt"; then
        echo "ET_REL_CHECK_FAILED=$module" | tee -a "$LOGDIR/module-verification-errors.txt"
        return 1
    fi
    if ! grep -Eiq 'ei_osabi:.*ELFOSABI_SOLARIS|OS ABI:.*Solaris' "$LOGDIR/$module-elf-header.txt"; then
        echo "SOLARIS_OSABI_CHECK_FAILED=$module" | tee -a "$LOGDIR/module-verification-errors.txt"
        return 1
    fi
    if ! grep -Fq '.SUNW_ctf' "$LOGDIR/$module-elf-sections.txt"; then
        echo "SUNW_CTF_SECTION_MISSING=$module" | tee -a "$LOGDIR/module-verification-errors.txt"
        return 1
    fi
    if ! "$CTFDUMP" -h "$path" > "$LOGDIR/$module-ctf-header.txt" 2> "$LOGDIR/$module-ctf-header.stderr"; then
        echo "CTFDUMP_HEADER_FAILED=$module" | tee -a "$LOGDIR/module-verification-errors.txt"
        cat "$LOGDIR/$module-ctf-header.stderr" | tee -a "$LOGDIR/module-verification-errors.txt"
        return 1
    fi
    if ! "$CTFDUMP" -t "$path" > "$LOGDIR/$module-ctf-types.txt" 2> "$LOGDIR/$module-ctf-types.stderr"; then
        echo "CTFDUMP_TYPES_FAILED=$module" | tee -a "$LOGDIR/module-verification-errors.txt"
        cat "$LOGDIR/$module-ctf-types.stderr" | tee -a "$LOGDIR/module-verification-errors.txt"
        return 1
    fi
    if [ ! -s "$LOGDIR/$module-ctf-header.txt" ] || [ ! -s "$LOGDIR/$module-ctf-types.txt" ]; then
        echo "CTF_DATA_EMPTY=$module" | tee -a "$LOGDIR/module-verification-errors.txt"
        return 1
    fi
    for symbol in _init _fini _info; do
        if ! grep -Fq "$symbol" "$LOGDIR/$module-elf-symbols.txt"; then
            echo "KERNEL_MODULE_SYMBOL_MISSING=$module:$symbol" | tee -a "$LOGDIR/module-verification-errors.txt"
            return 1
        fi
    done
    if ! /usr/bin/digest -a sha256 "$path" > "$LOGDIR/$module-sha256.txt"; then
        echo "MODULE_HASH_FAILED=$module" | tee -a "$LOGDIR/module-verification-errors.txt"
        return 1
    fi
    ls -l "$path" > "$LOGDIR/$module-size.txt"
    echo "MODULE_VERIFY=PASS $module" | tee -a "$LOGDIR/module-verification.log"
    return 0
}

: > "$LOGDIR/module-verification.log"
: > "$LOGDIR/module-verification-errors.txt"
module_fail=0
for module in i2cnex intel_lpss_i2c tp_iichid; do
    if verify_module "$module"; then
        :
    else
        module_fail=1
    fi
done

if [ "$module_fail" -ne 0 ]; then
    echo "TARGET_MODULES_ELF_CTF_DEPENDENCIES=FAIL" > "$LOGDIR/module-verification-status.txt"
    {
        echo "FULL_NIGHTLY_EXIT_CODE=$nightly_rc"
        echo "TARGET_MODULES=FAIL"
        echo "kernel_commit=c893fd03ad8b8be59f62b9f3a1573835ff5b1b67"
        echo "kernel_tree=9d4100ed5e07833d4ccabb21341749c11dbfb6ee"
        echo "physical_hardware_test=NOT_RUN"
    } > "$LOGDIR/build-summary.txt"
    exit 1
fi

if ! grep -Fq 'i2cnex' "$LOGDIR/tp_iichid-elf-dependencies.txt"; then
    echo "TP_IICHID_I2CNEX_DEPENDENCY_MISSING" > "$LOGDIR/module-verification-errors.txt"
    echo "TARGET_MODULES_ELF_CTF_DEPENDENCIES=FAIL" > "$LOGDIR/module-verification-status.txt"
    exit 1
fi
if ! grep -Fq 'i2cnex' "$LOGDIR/intel_lpss_i2c-elf-dependencies.txt"; then
    echo "LPSS_I2CNEX_DEPENDENCY_MISSING" > "$LOGDIR/module-verification-errors.txt"
    echo "TARGET_MODULES_ELF_CTF_DEPENDENCIES=FAIL" > "$LOGDIR/module-verification-status.txt"
    exit 1
fi
if ! grep -Fq 'acpica' "$LOGDIR/intel_lpss_i2c-elf-dependencies.txt"; then
    echo "LPSS_ACPICA_DEPENDENCY_MISSING" > "$LOGDIR/module-verification-errors.txt"
    echo "TARGET_MODULES_ELF_CTF_DEPENDENCIES=FAIL" > "$LOGDIR/module-verification-status.txt"
    exit 1
fi

{
    echo "PROTO_ROOT=$PROTO"
    echo "FIRMWARE_HEADER_PROTO=PASS"
    for module in i2cnex intel_lpss_i2c tp_iichid; do
        echo "MODULE_$module=$(digest -a sha256 "$PROTO/kernel/drv/amd64/$module")"
        echo "MODULE_${module}_SIZE=$(wc -c < "$PROTO/kernel/drv/amd64/$module" | tr -d ' ')"
    done
    echo "PROTO_RESULT=PASS"
} > "$LOGDIR/proto-result.txt"
echo "TARGET_MODULES_ELF_CTF_DEPENDENCIES=PASS" > "$LOGDIR/module-verification-status.txt"
echo "REQUIRED_DRIVER_MODULES=PASS" > "$LOGDIR/required-driver-modules-status.txt"

# Prove the V2 entry point is actually present in the linked provider ELF
# and imported by the HID consumer. A mapfile source match alone is not enough.
mkdir -p "$LOGDIR/linked-symbol-tables"
PROVIDER_ELF="$PROTO/kernel/drv/amd64/i2cnex"
CONSUMER_ELF="$PROTO/kernel/drv/amd64/tp_iichid"
test -s "$PROVIDER_ELF"
test -s "$CONSUMER_ELF"
/usr/bin/elfdump -s "$PROVIDER_ELF" > "$LOGDIR/linked-symbol-tables/i2cnex.symbols"
/usr/bin/elfdump -s "$CONSUMER_ELF" > "$LOGDIR/linked-symbol-tables/tp_iichid.symbols"
python3 - "$LOGDIR/linked-symbol-tables/i2cnex.symbols" \
    "$LOGDIR/linked-symbol-tables/tp_iichid.symbols" <<'PYSYM'
import re, sys
name = "i2c_client_transfer_tagged"
def rows(path):
    with open(path, encoding="utf-8", errors="replace") as stream:
        return [line for line in stream if name in line]
provider = rows(sys.argv[1])
consumer = rows(sys.argv[2])
def defined_global(line):
    upper = line.upper()
    return re.search(r"\b(?:GLOBAL|GLOB)\b", upper) is not None and not re.search(r"\b(?:UNDEF|UND)\b", upper)
def undefined_import(line):
    upper = line.upper()
    return re.search(r"\b(?:GLOBAL|GLOB)\b", upper) is not None and bool(re.search(r"\b(?:UNDEF|UND)\b", upper))
if not any(defined_global(line) for line in provider):
    print("PROVIDER_DEFINED_GLOBAL_SYMBOL=MISSING", file=sys.stderr)
    raise SystemExit(1)
if not any(undefined_import(line) for line in consumer):
    print("CONSUMER_UNDEFINED_IMPORT=MISSING", file=sys.stderr)
    raise SystemExit(1)
print("PROVIDER_DEFINED_GLOBAL_SYMBOL=PASS i2cnex:" + name)
print("CONSUMER_UNDEFINED_IMPORT=PASS tp_iichid:" + name)
PYSYM
{
    echo "TAGGED_CLIENT_API_PROVIDER=i2cnex"
    echo "TAGGED_CLIENT_API_CONSUMER=tp_iichid"
    echo "TAGGED_CLIENT_API_LINK_VISIBILITY=PASS i2c_client_transfer_tagged"
} > "$LOGDIR/tagged-api-symbol-verification.txt"

PKGNAME="CHUWI-TOUCHPAD-PRODUCTION-OPENINDIANA-2026.10"
PKGROOT="$LOGDIR/$PKGNAME"
mkdir -p "$PKGROOT/kernel/drv/amd64" "$PKGROOT/kernel/drv"
cp -p "$PROTO/kernel/drv/amd64/i2cnex" "$PKGROOT/kernel/drv/amd64/i2cnex"
cp -p "$PROTO/kernel/drv/amd64/intel_lpss_i2c" "$PKGROOT/kernel/drv/amd64/intel_lpss_i2c"
cp -p "$PROTO/kernel/drv/amd64/tp_iichid" "$PKGROOT/kernel/drv/amd64/tp_iichid"
cp -p "$PROTO/kernel/drv/intel_lpss_i2c.conf" "$PKGROOT/kernel/drv/intel_lpss_i2c.conf"
cp "$GITHUB_WORKSPACE/touchpad-production/package/tp_iichid.dacf" "$PKGROOT/tp_iichid.dacf"
cp "$GITHUB_WORKSPACE/touchpad-production/package/package-manifest.p5m" "$PKGROOT/package-manifest.p5m"
PKGFMT_OUTPUT=v2 /usr/bin/pkgfmt "$PKGROOT/package-manifest.p5m" \
    > "$LOGDIR/package-manifest-pkgfmt.stdout" \
    2> "$LOGDIR/package-manifest-pkgfmt.stderr"
PKGFMT_OUTPUT=v2 /usr/bin/pkgfmt -c "$PKGROOT/package-manifest.p5m" \
    > "$LOGDIR/package-manifest-pkgfmt-check.stdout" \
    2> "$LOGDIR/package-manifest-pkgfmt-check.stderr"
{
    echo "PACKAGE_MANIFEST_FORMAT=PASS"
    digest -a sha256 "$PKGROOT/package-manifest.p5m"
} > "$LOGDIR/package-manifest-status.txt"
cp "$GITHUB_WORKSPACE/touchpad-production/package/install.sh" "$PKGROOT/install.sh"
cp "$GITHUB_WORKSPACE/touchpad-production/package/uninstall.sh" "$PKGROOT/uninstall.sh"
cp "$GITHUB_WORKSPACE/touchpad-production/package/rollback.sh" "$PKGROOT/rollback.sh"
cp "$GITHUB_WORKSPACE/touchpad-production/package/verify-package.sh" "$PKGROOT/verify-package.sh"
cp "$GITHUB_WORKSPACE/touchpad-production/README.md" "$PKGROOT/README.md"
cp "$GITHUB_WORKSPACE/touchpad-production/package/INSTALL-RU.md" "$PKGROOT/INSTALL-RU.md"
cat > "$PKGROOT/BUILD-IDENTITY.txt" <<IDENTITY
ILLUMOS_COMMIT=c893fd03ad8b8be59f62b9f3a1573835ff5b1b67
ILLUMOS_TREE=9d4100ed5e07833d4ccabb21341749c11dbfb6ee
KERNEL_UNAME_VERSION=illumos-c893fd03ad8b8be59f62b9f3a1573835ff5b1b67
REPOSITORY_COMMIT=${GITHUB_SHA:-unknown}
PRODUCTION_RUN_ID=${GITHUB_RUN_ID:-unknown}
WORKFLOW_ID=BUILD68-CANDIDATE-OPENINDIANA
PATCH_SERIES_COUNT=31
PATCH_0025_SHA256=e0f9ccd8277df8a1afdf11cc8392e70e9ed8f94e0a3ab6c696d9e7acf6072c9d
PATCH_0026_SHA256=6a56e86d0b22f11bc698daf853e27ce71a81709bab1553e226e7b5926e0e1502
PATCH_0027_SHA256=4a51288d3b034e62dafe6e911f1d68a88ecb37dee1b4483f5d61081fbb5395fd
PATCH_0028_SHA256=314585b66d59cfa57e90b1dab6d8622326e74019379a9aeada9e5ea03eaa4358
PATCH_0029_SHA256=3e6639c608d9157f9f20474e8aefe465c0cf0cab711b02e716405615510a24da
PATCH_0030_SHA256=fa01dd4c18424c318aac91b655b099fa7817e392608455609c0eef4ad8b23348
PATCH_0031_SHA256=4e0d8ee46470b41a5102cb728ddfe9c593cd13628a4993088efd0ca46287376b
PATCH_MANIFEST_SHA256=80d97c9cc5406e0111f15a1063afc709423e64ab64b7f11a43ce66342603aaf7
IDENTITY
if grep -Eq '^(REPOSITORY_COMMIT|PRODUCTION_RUN_ID)=unknown$' "$PKGROOT/BUILD-IDENTITY.txt"; then
    echo "PACKAGE_BUILD_IDENTITY_INCOMPLETE" > "$LOGDIR/package-status.txt"
    exit 1
fi
chmod 0755 "$PKGROOT/install.sh" "$PKGROOT/uninstall.sh" "$PKGROOT/rollback.sh" "$PKGROOT/verify-package.sh"
cd "$PKGROOT"
: > PACKAGE.SHA256
find . -type f ! -name PACKAGE.SHA256 -print | sed 's|^\./||' | sort > "$LOGDIR/package-file-list.txt"
while IFS= read -r rel; do
    hash=$(/usr/bin/digest -a sha256 "$rel")
    echo "$hash  $rel" >> PACKAGE.SHA256
done < "$LOGDIR/package-file-list.txt"
PACKAGE_ZIP="$LOGDIR/CHUWI-TOUCHPAD-PRODUCTION-OPENINDIANA-2026.10.zip"
python3 - "$PKGROOT" "$PACKAGE_ZIP" <<'PYZIP'
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile
root = Path(sys.argv[1]).resolve()
archive = Path(sys.argv[2])
with ZipFile(archive, "w", compression=ZIP_DEFLATED, compresslevel=9) as output:
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        output.write(path, path.relative_to(root.parent))
PYZIP
python3 -m zipfile -t "$PACKAGE_ZIP" > "$LOGDIR/package-zip-integrity.txt"
mkdir -p "$LOGDIR/package-clean-reextract"
python3 - "$PACKAGE_ZIP" "$LOGDIR/package-clean-reextract" <<'PYUNZIP'
from pathlib import Path
import os
import stat
import sys
from zipfile import ZipFile
archive = Path(sys.argv[1])
destination = Path(sys.argv[2]).resolve()
with ZipFile(archive) as source:
    bad = source.testzip()
    if bad:
        raise SystemExit(f"ZIP_CRC_FAILURE={bad}")
    infos = source.infolist()
    for info in infos:
        target = (destination / info.filename).resolve()
        if target != destination and destination not in target.parents:
            raise SystemExit(f"unsafe ZIP entry: {info.filename}")
    source.extractall(destination)
    mode_restores = 0
    for info in infos:
        if info.is_dir():
            continue
        extracted = (destination / info.filename).resolve()
        archived_mode = (info.external_attr >> 16) & 0xFFFF
        if archived_mode:
            os.chmod(extracted, stat.S_IMODE(archived_mode))
            mode_restores += 1
print(f"ZIP_UNIX_MODE_RESTORE=PASS files={mode_restores}")
print("ZIP_INDEPENDENT_EXTRACTION=PASS")
PYUNZIP
STAGING="$LOGDIR/package-clean-reextract/$PKGNAME"
cmp "$PROTO/kernel/drv/amd64/i2cnex" "$STAGING/kernel/drv/amd64/i2cnex"
cmp "$PROTO/kernel/drv/amd64/intel_lpss_i2c" "$STAGING/kernel/drv/amd64/intel_lpss_i2c"
cmp "$PROTO/kernel/drv/amd64/tp_iichid" "$STAGING/kernel/drv/amd64/tp_iichid"
test -x "$STAGING/verify-package.sh"
(cd "$STAGING" && ./verify-package.sh) > "$LOGDIR/package-staging-verification.stdout" 2> "$LOGDIR/package-staging-verification.stderr"
/usr/bin/digest -a sha256 "$PACKAGE_ZIP" > "$PACKAGE_ZIP.sha256"
ls -l "$PACKAGE_ZIP" > "$LOGDIR/package-size.txt"
echo "PRODUCTION_PACKAGE=PASS" > "$LOGDIR/package-status.txt"
echo "PRODUCTION_PACKAGE_FORMAT=DRIVER_OFFLINE_ZIP_NOT_IPS_REPOSITORY" >> "$LOGDIR/package-status.txt"
{
    echo "FULL_NIGHTLY_EXIT_CODE=$nightly_rc"
    if [ "$nightly_rc" -eq 0 ]; then
        echo "FULL_NIGHTLY=PASS"
    else
        echo "FULL_NIGHTLY=FAIL"
    fi
    echo "EXACT_TARGET_KERNEL_MODULES=PASS"
    echo "ELF_CTF_DEPENDENCIES=PASS"
    echo "INSTALLABLE_PACKAGE=PASS"
    echo "INSTALLER_ZIP=$LOGDIR/CHUWI-TOUCHPAD-PRODUCTION-OPENINDIANA-2026.10.zip"
    echo "PRODUCTION_RUN_ID=${GITHUB_RUN_ID:-unknown}"
    echo "kernel_commit=c893fd03ad8b8be59f62b9f3a1573835ff5b1b67"
    echo "kernel_tree=9d4100ed5e07833d4ccabb21341749c11dbfb6ee"
    echo "physical_hardware_test=NOT_RUN"
} > "$LOGDIR/build-summary.txt"

# This final gate is shared with the host's dynamic shell regression harness.
# Any non-zero nightly result remains fatal even when module/package evidence
# was collected successfully above. With errexit restored, failure exits here.
production_require_nightly_success "$nightly_rc" >> "$LOGDIR/build-summary.txt"
