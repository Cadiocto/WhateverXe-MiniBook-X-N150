#!/bin/ksh93
set -eu

LOGDIR="$GITHUB_WORKSPACE/touchpad-production-logs"
WORKSPACE="$HOME/illumos-touchpad-production"
mkdir -p "$LOGDIR" "$WORKSPACE"
cd "$WORKSPACE"
rm -rf "$WORKSPACE/illumos-gate"
git clone https://github.com/illumos/illumos-gate.git
cd illumos-gate
git checkout --detach c893fd03ad8b8be59f62b9f3a1573835ff5b1b67
test "$(git rev-parse HEAD)" = "c893fd03ad8b8be59f62b9f3a1573835ff5b1b67"
test "$(git rev-parse 'HEAD^{tree}')" = "9d4100ed5e07833d4ccabb21341749c11dbfb6ee"
test -z "$(git status --porcelain)"
echo "ILLUMOS_COMMIT=$(git rev-parse HEAD)" > "$LOGDIR/source-identity.txt"
echo "ILLUMOS_TREE=$(git rev-parse 'HEAD^{tree}')" >> "$LOGDIR/source-identity.txt"

BOOT="$GITHUB_WORKSPACE/touchpad-production/patches/bootstrap/extracted/phaseh-production-patch-bundle/patches"
LATE="$GITHUB_WORKSPACE/touchpad-production/patches"
PATCHES="
0001-i2cnex-firmware-children.patch
0002-intel-lpss-i2c-driver-build.patch
0003-intel-lpss-i2c-pci-alias.patch
0004-intel-lpss-i2c-source.patch
0005-phase-e-provider-safety-and-timing.patch
0006-phase-e-i2cnex-fw-port-detach-accounting.patch
0007-phase-e-firmware-locking-and-identity.patch
0008-phase-f-acpica-boundary-and-contract-fixes.patch
0009-i2c-client-v1-raw-transfer.patch
0010-intel-lpss-i2c-v1-raw-provider.patch
0011-allow-gpio-less-acpi-i2c-hid-polling.patch
0012-runtime-hid-config-register-acpi-dsm.patch
0013-tp-iichid-native-client-attach.patch
0014-tp-iichid-kernel-input-objects.patch
0015-tp-iichid-kernel-input-dispatch-and-vuid.patch
0016-tp-iichid-consms-dacf-link.patch
0017-tp-iichid-streams-ioctl-and-recovery-fix.patch
0018-intel-kernel-source-build-rules.patch
"
: > "$LOGDIR/patch-application.log"
for name in $PATCHES; do
    case "$name" in
        0001-*|0002-*|0003-*|0004-*|0005-*|0006-*|0007-*|0008-*|0009-*|0010-*|0011-*|0012-*|0013-*)
            if [ -s "$LATE/$name" ]; then
                patch="$LATE/$name"
            else
                patch="$BOOT/$name"
            fi
            ;;
        *) patch="$LATE/$name" ;;
    esac
    test -s "$patch"
    patch_sha=$(/usr/bin/digest -a sha256 "$patch")
    echo "APPLY $name SHA256=$patch_sha" | tee -a "$LOGDIR/patch-application.log"
    git apply --stat "$patch" >> "$LOGDIR/patch-application.log"
    git apply --check "$patch" 2>&1 | tee -a "$LOGDIR/patch-application.log"
    git apply "$patch"
    git diff --check 2>&1 | tee -a "$LOGDIR/patch-application.log"
    echo "PASS $name" | tee -a "$LOGDIR/patch-application.log"
done

TARGET="$WORKSPACE/illumos-gate"
OVERLAY="$GITHUB_WORKSPACE/touchpad-production/driver"
python3 "$GITHUB_WORKSPACE/touchpad-production/build/fix-illumos-kernel-compile.py" \
    "$TARGET" "$OVERLAY" "$LOGDIR/compile-compat-fixes.txt"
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
test -x /usr/bin/pkgfmt
cp -p "$PKGMANIFEST" "$LOGDIR/system-i2c.p5m.pre-pkgfmt"
PKGFMT_OUTPUT=v2 /usr/bin/pkgfmt "$PKGMANIFEST"
PKGFMT_OUTPUT=v2 /usr/bin/pkgfmt -c "$PKGMANIFEST"
if diff -u "$LOGDIR/system-i2c.p5m.pre-pkgfmt" "$PKGMANIFEST" > "$LOGDIR/system-i2c.p5m.pkgfmt.diff"; then
    echo "PKGFMT_CHANGED=NO" > "$LOGDIR/pkgfmt-status.txt"
else
    diff_rc=$?
    if [ "$diff_rc" -ne 1 ]; then
        exit "$diff_rc"
    fi
    echo "PKGFMT_CHANGED=YES" > "$LOGDIR/pkgfmt-status.txt"
fi
echo "PKGFMT_SYSTEM_I2C=PASS" >> "$LOGDIR/pkgfmt-status.txt"
digest -a sha256 "$PKGMANIFEST" > "$LOGDIR/system-i2c.p5m.sha256"
git status --short > "$LOGDIR/target-changed-paths.txt"
git diff --stat > "$LOGDIR/target-diff-stat.txt"
git diff --check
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
echo 'export VERSION=illumos-c893fd03ad' >> /tmp/chuwi-touchpad-illumos.env
echo 'export PERL_VERSION="5.42"' >> /tmp/chuwi-touchpad-illumos.env
echo 'export PERL_PKGVERS="-542"' >> /tmp/chuwi-touchpad-illumos.env
echo 'export PERL_VARIANT="-thread-multi"' >> /tmp/chuwi-touchpad-illumos.env
echo 'export BUILDPERL32="#"' >> /tmp/chuwi-touchpad-illumos.env
echo "export BUILDVERSION_EXEC='git describe --always --all --long --dirty'" >> /tmp/chuwi-touchpad-illumos.env
PERLROOT="/usr/perl5/5.42"
PERL_ARCH64=$("$PERLROOT/bin/perl" -MConfig -e 'print $Config{archname}')
test "$PERL_ARCH64" = "i86pc-solaris-thread-multi-64"
test -r "$PERLROOT/lib/$PERL_ARCH64/CORE/EXTERN.h"
{
    echo "NIGHTLY_OPTIONS=-FnD"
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

set +e
ksh93 -x tools/scripts/nightly /tmp/chuwi-touchpad-illumos.env > "$LOGDIR/nightly-console.log" 2>&1
nightly_rc=$?
set -e
echo "$nightly_rc" > "$LOGDIR/nightly-exit-code.txt"
NIGHTLY_LOG="$CODEMGR_WS/log/latest/nightly.log"
if [ -s "$NIGHTLY_LOG" ]; then
    cp "$NIGHTLY_LOG" "$LOGDIR/nightly.log"
else
    find "$CODEMGR_WS/log" -maxdepth 4 -type f -print > "$LOGDIR/available-build-logs.txt" || true
    exit 1
fi
find "$CODEMGR_WS/log" -maxdepth 4 -type f | while read f; do cp -p "$f" "$LOGDIR/" 2>/dev/null || true; done
grep -n -i -B 4 -A 8 -E "tp_iichid|intel_lpss_i2c|i2cnex" "$LOGDIR/nightly.log" > "$LOGDIR/touchpad-build-context.txt" || true
grep -n -i -B 3 -A 6 -E "error:|fatal error:|undefined symbol|cannot find|make: \*\*\*" "$LOGDIR/nightly.log" > "$LOGDIR/compiler-linker-errors.txt" || true

if [ "$nightly_rc" -eq 0 ]; then
    echo "FULL_NIGHTLY=PASS" > "$LOGDIR/nightly-status.txt"
else
    echo "FULL_NIGHTLY=FAIL" > "$LOGDIR/nightly-status.txt"
    echo "nightly_exit_code=$nightly_rc" >> "$LOGDIR/nightly-status.txt"
    echo "::warning::The full illumos nightly returned $nightly_rc; checking whether all three requested kernel modules were nevertheless built and verified."
fi

PROTO="$CODEMGR_WS/proto/root_i386"
# illumos nightly builds its host-side CTF dumper in the onbld proto tree.
CTFDUMP="$CODEMGR_WS/usr/src/tools/proto/root_i386-nd/opt/onbld/bin/i386/ctfdump"
if [ ! -x "$CTFDUMP" ]; then
    CTFDUMP=$(command -v ctfdump 2>/dev/null || true)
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
    if ! grep -Eq 'ELFCLASS64|ELF 64-bit' "$LOGDIR/$module-elf-header.txt"; then
        echo "ELFCLASS64_CHECK_FAILED=$module" | tee -a "$LOGDIR/module-verification-errors.txt"
        return 1
    fi
    if ! grep -Eq 'EM_AMD64|AMD64' "$LOGDIR/$module-elf-header.txt"; then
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

echo "TARGET_MODULES_ELF_CTF_DEPENDENCIES=PASS" > "$LOGDIR/module-verification-status.txt"
echo "REQUIRED_DRIVER_MODULES=PASS" > "$LOGDIR/required-driver-modules-status.txt"

PKGNAME="CHUWI-TOUCHPAD-OPENINDIANA-2026.10"
PKGROOT="$LOGDIR/$PKGNAME"
mkdir -p "$PKGROOT/kernel/drv/amd64" "$PKGROOT/kernel/drv"
cp -p "$PROTO/kernel/drv/amd64/i2cnex" "$PKGROOT/kernel/drv/amd64/i2cnex"
cp -p "$PROTO/kernel/drv/amd64/intel_lpss_i2c" "$PKGROOT/kernel/drv/amd64/intel_lpss_i2c"
cp -p "$PROTO/kernel/drv/amd64/tp_iichid" "$PKGROOT/kernel/drv/amd64/tp_iichid"
cp -p "$PROTO/kernel/drv/intel_lpss_i2c.conf" "$PKGROOT/kernel/drv/intel_lpss_i2c.conf"
cp "$GITHUB_WORKSPACE/touchpad-production/package/tp_iichid.dacf" "$PKGROOT/tp_iichid.dacf"
cp "$GITHUB_WORKSPACE/touchpad-production/package/package-manifest.p5m" "$PKGROOT/package-manifest.p5m"
PKGFMT_OUTPUT=v2 /usr/bin/pkgfmt "$PKGROOT/package-manifest.p5m"
PKGFMT_OUTPUT=v2 /usr/bin/pkgfmt -c "$PKGROOT/package-manifest.p5m"
cp "$GITHUB_WORKSPACE/touchpad-production/package/install.sh" "$PKGROOT/install.sh"
cp "$GITHUB_WORKSPACE/touchpad-production/package/uninstall.sh" "$PKGROOT/uninstall.sh"
cp "$GITHUB_WORKSPACE/touchpad-production/package/rollback.sh" "$PKGROOT/rollback.sh"
cp "$GITHUB_WORKSPACE/touchpad-production/package/verify-package.sh" "$PKGROOT/verify-package.sh"
cp "$GITHUB_WORKSPACE/touchpad-production/README.md" "$PKGROOT/README.md"
chmod 0755 "$PKGROOT/install.sh" "$PKGROOT/uninstall.sh" "$PKGROOT/rollback.sh" "$PKGROOT/verify-package.sh"
cd "$PKGROOT"
: > PACKAGE.SHA256
find . -type f ! -name PACKAGE.SHA256 -print | sort | while read rel; do
    hash=$(/usr/bin/digest -a sha256 "$rel")
    echo "$hash  $rel" >> PACKAGE.SHA256
done
mkdir -p "$LOGDIR/package-clean-reextract"
tar -czf "$LOGDIR/$PKGNAME.tar.gz" -C "$LOGDIR" "$PKGNAME"
tar -xzf "$LOGDIR/$PKGNAME.tar.gz" -C "$LOGDIR/package-clean-reextract"
cd "$LOGDIR/package-clean-reextract/$PKGNAME"
./verify-package.sh
/usr/bin/digest -a sha256 "$LOGDIR/$PKGNAME.tar.gz" > "$LOGDIR/$PKGNAME.tar.gz.sha256"
ls -l "$LOGDIR/$PKGNAME.tar.gz" > "$LOGDIR/package-size.txt"
echo "PRODUCTION_PACKAGE=PASS" > "$LOGDIR/package-status.txt"
{
    echo "FULL_NIGHTLY_EXIT_CODE=$nightly_rc"
    if [ "$nightly_rc" -eq 0 ]; then
        echo "FULL_NIGHTLY=PASS"
    else
        echo "FULL_NIGHTLY=FAIL_UNRELATED_PHASES_MAY_HAVE_FAILED"
    fi
    echo "EXACT_TARGET_KERNEL_MODULES=PASS"
    echo "ELF_CTF_DEPENDENCIES=PASS"
    echo "INSTALLABLE_PACKAGE=PASS"
    echo "kernel_commit=c893fd03ad8b8be59f62b9f3a1573835ff5b1b67"
    echo "kernel_tree=9d4100ed5e07833d4ccabb21341749c11dbfb6ee"
    echo "physical_hardware_test=NOT_RUN"
} > "$LOGDIR/build-summary.txt"
