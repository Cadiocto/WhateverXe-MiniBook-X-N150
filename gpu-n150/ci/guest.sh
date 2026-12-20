#!/usr/bin/bash
# Runs only in the disposable OpenIndiana guest. No module registration.
set -Eeuo pipefail
export LC_ALL=C
export PATH=/usr/gcc/14/bin:/opt/onbld/bin/i386:/opt/onbld/bin:/usr/bin:/usr/sbin:/usr/gnu/bin
W=$GITHUB_WORKSPACE
E=$W/evidence
C=$W/gpu-n150/ci
mkdir -p "$E" "$W/static-inputs"
exec > >(tee -a "$E/guest.log") 2>&1
phase=bootstrap
work=
finish() {
    rc=$?
    trap - EXIT
    set +e
    printf '%s\t%s\t%s\n' "$phase" "$rc" "$(date -u +%FT%TZ)" > "$E/guest.exit"
    if [[ -n $work && -d $work/drm ]]; then
        python3 "$C/collect.py" "$work" "$W" > "$E/collect.log" 2>&1
        cr=$?
        echo "$cr" > "$E/collect.exit"
        if (( cr && !rc )); then rc=$cr; fi
    fi
    echo "guest final rc=$rc phase=$phase"
    exit "$rc"
}
trap finish EXIT
phase_start() {
    phase=$1
    printf '%s\t%s\n' "$phase" "$(date -u +%FT%TZ)" | tee -a "$E/timeline.tsv"
}
step() {
    phase_start "$1"
    shift
    local rc=0
    "$@" || rc=$?
    printf '%s\t%s\n' "$phase" "$rc" >> "$E/steps.tsv"
    return "$rc"
}
test "$(uname -s)" = SunOS
test "$(isainfo -k)" = amd64
grep -q OpenIndiana /etc/release
work=/var/tmp/oi-gpu.native
mkdir -m 700 "$work"
cd "$work"
{
    uname -srvmp
    cat /etc/release
    cat /etc/versions/build
    isainfo -kv
    psrinfo
    prtconf | grep 'Memory size' || :
    df -h .
    swap -s
} | tee "$E/guest.txt"
pkg list -Hv > "$E/packages-before.txt"
phase_start packages
# Use only the contents of the verified guest image. No IPS upgrades.
step installed-tools pkg list developer/gcc-14 developer/build/onbld developer/build/gnu-make developer/versioning/git shell/ksh93 runtime/perl-542
cp "$E/packages-before.txt" "$E/packages.txt"
grep -Fq 'developer/build/onbld@0.5.11-2026.0.0.23356:' "$E/packages.txt"
for t in /usr/bin/dmake /usr/bin/ld /usr/gcc/14/bin/gcc /usr/gnu/bin/ln /usr/gnu/bin/tar /usr/gnu/bin/nm /opt/onbld/bin/i386/ctfconvert pkgrepo pkgsend pkglint elfdump python3; do
    command -v "$t" || { echo "Missing native tool $t"; exit 14; }
done
phase_start transfer
cp "$W/gpu-inputs.tar" .
python3 "$C/verify.py" "$E/transfer.sha256"
/usr/gnu/bin/tar --no-same-owner -xf gpu-inputs.tar
rm gpu-inputs.tar
stage=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["stage"])' "$C/request.json")
if [[ $stage = R12-REPLAY ]]; then
    step run012-regressions python3 -Bu "$C/qualify_run012.py" "$W" "$work" "$E"
    pkg list -Hv > "$E/packages-after.txt"
    step packages-unchanged cmp "$E/packages-before.txt" "$E/packages-after.txt"
    phase_start replay-complete
    exit 0
fi
if [[ $stage = R11-P0[123456789] || $stage = R11-P10 || $stage = R11-P11 || $stage = R12-D01 || $stage = R12-J0[12] || $stage = R12-K0[12] ]]; then
    if [[ $stage = R12-K0[12] ]]; then
        step inventory python3 -Bu "$W/gpu-n150/run012/probe12.py" guest "$E"
    elif [[ $stage = R12-D01 || $stage = R12-J0[12] ]]; then
        step inventory python3 -Bu "$W/gpu-n150/run012/desktop12.py" guest "$E"
    elif [[ $stage = R11-P0[456789] || $stage = R11-P10 || $stage = R11-P11 ]]; then
        step inventory python3 -Bu "$W/gpu-n150/run011/desk_trial11.py" guest "$E"
    elif [[ $stage = R11-P03 ]]; then
        step inventory python3 -Bu "$W/gpu-n150/run011/witness11.py" guest "$E"
    elif [[ $stage = R11-P01 ]]; then
        step inventory python3 -Bu "$W/gpu-n150/run011/sources11.py" guest "$E"
    else
        step inventory python3 -Bu "$W/gpu-n150/run011/ips11.py" guest "$work/components" "$E"
    fi
    pkg list -Hv > "$E/packages-after.txt"
    step packages-unchanged cmp "$E/packages-before.txt" "$E/packages-after.txt"
    phase_start inventory-complete
    exit 0
fi
if [[ $stage = R11-N0[12] || $stage = R10-X0[123] || $stage = R9-U0[12345] || $stage = R8-S0[123456789] || $stage = R8-S10 ]]; then
    scope=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["scope"])' "$C/request.json")
    builder=run008/build.py
    if [[ $stage = R9-U0[12345] ]]; then builder=run009/build9.py; fi
    if [[ $stage = R10-X0[123] ]]; then builder=run010/build10.py; fi
    if [[ $stage = R11-N0[12] ]]; then builder=run011/build11.py; fi
    step stack-build python3 -Bu "$W/gpu-n150/$builder" "$work/components" "$E" "$scope"
    pkg list -Hv > "$E/packages-after.txt"
    step packages-unchanged cmp "$E/packages-before.txt" "$E/packages-after.txt"
    phase_start stack-complete
    exit 0
fi
if [[ $stage = R7-F0[23] ]]; then
    # Fresh VM for F only. No driver sources, KMOD, hosted Rust or prior binaries.
    step userland-build python3 -Bu "$W/gpu-n150/run007/focus_build.py" "$work/components" "$E"
    pkg list -Hv > "$E/packages-after.txt"
    step packages-unchanged cmp "$E/packages-before.txt" "$E/packages-after.txt"
    phase_start userland-complete
    exit 0
fi
# Standalone value tests, independent of all kmod translation units.
if [[ $stage = R4-R* || $stage = R[567]-R* || $stage = R10-K0[12] || $stage = N4-R* ]]; then
    Q=$W/gpu-n150/run004
    mkdir offline
    cd offline
    step platform-source python3 -B "$Q/source_check.py" "$work/drm"
    step offline-cc /usr/gcc/14/bin/gcc -m64 -std=c11 -O2 -Wall -Wextra -Werror -pedantic \
        "$Q/candidate.c" "$Q/test_candidate.c" -o candidate
    step offline-native ./candidate
    step memory-tests python3 -B "$Q/test_safety.py" -v
    if [[ $stage = R[567]-R* || $stage = R10-K0[12] ]]; then
        Q5=$W/gpu-n150/run005
        step attach-traces python3 -Bu "$Q5/isolate.py" "$work/drm"
        step resource-models python3 -B -m unittest discover -s "$Q5" -v
    fi
    if [[ $stage = R[67]-R* || $stage = R10-K0[12] ]]; then
        Q6=$W/gpu-n150/run006
        step typed-snapshots python3 -Bu "$Q6/qualify.py" "$work/drm"
        step bo-lifetime python3 -Bu "$Q6/lifetime.py"
    fi
    step reader-tests python3 -B "$Q/test_collector.py" -v
    step reader python3 -I -B "$Q/chuwi_abi.py"
    step reader-ctf python3 -B "$Q/vm_check.py" "$E"
    cd "$work"
fi
export HOME=$work/home RUSTUP_HOME=$work/rustup CARGO_HOME=$work/cargo
mkdir -p "$HOME" "$RUSTUP_HOME" "$CARGO_HOME"
export PATH="$CARGO_HOME/bin:$PATH"
phase_start toolchain
# The official illumos rustup binaries have no GCC runtime RUNPATH.
# Find the native 64-bit libraries without changing system linker defaults.
export CC=/usr/gcc/14/bin/gcc LD=/usr/bin/ld
{
    for name in libgcc_s.so.1 libssp.so.0 libstdc++.so.6; do
        "$CC" -m64 -print-file-name="$name"
    done
    find /usr/gcc -name libgcc_s.so.1 -o -name libssp.so.0 -o -name libstdc++.so.6
} | tee "$E/runtime-files.txt"
runtime=$(python3 - "$E/runtime-files.txt" <<'PYR'
from pathlib import Path
import sys
dirs=[]
for s in Path(sys.argv[1]).read_text().splitlines():
    p=Path(s)
    if not p.is_absolute() or not p.is_file():
        continue
    with p.open('rb') as f:
        if f.read(5)!=b'\x7fELF\x02':
            continue
    d=str(p.parent.resolve())
    if d not in dirs:
        dirs.append(d)
print(':'.join(dirs))
PYR
)
test -n "$runtime"
export LD_LIBRARY_PATH_64="$runtime"
chmod 0755 ./rustup-init
/usr/bin/ldd ./rustup-init | tee "$E/ldd-rustup.txt"
if grep -iq 'not found' "$E/ldd-rustup.txt"; then exit 15; fi
./rustup-init -y --profile minimal --no-modify-path --default-toolchain none
export RUSTUP_AUTO_INSTALL=0
export RUST_TOOLCHAIN=nightly-2026-04-16
for group in stable nightly; do
    version=1.97.1
    if [[ $group = nightly ]]; then version=$RUST_TOOLCHAIN; fi
    dest="$RUSTUP_HOME/toolchains/$version-x86_64-unknown-illumos"
    mkdir -p "$dest"
    for package in "$group"/*.tar.xz; do
        tmp=$(mktemp -d "$work/installer.XXXXXX")
        /usr/gnu/bin/tar -xJf "$package" -C "$tmp"
        /usr/bin/bash "$tmp"/*/install.sh --prefix="$dest" --disable-ldconfig
        rm -rf "$tmp"
    done
    rustup run "$version" rustc -Vv
    cargo +"$version" --version
done
{
    "$CC" --version
    "$LD" -V 2>&1 || :
    rustup --version
    rustup toolchain list
    for v in 1.97.1 "$RUST_TOOLCHAIN"; do
        rustup run "$v" rustc -Vv
        cargo +"$v" -Vv
    done
    ls -l /usr/bin/dmake /opt/onbld/bin/i386/ctfconvert
    python3 --version
} | tee "$E/versions.txt"
test "$("$CC" -dumpfullversion)" = 14.3.0
grep -Fq '8bab26f4f' "$E/versions.txt"
grep -Fq 'e8e4541ff' "$E/versions.txt"
test -f "$dest/lib/rustlib/src/rust/library/core/src/lib.rs"
cmp "$E/build-std.lock" "$dest/lib/rustlib/src/rust/library/Cargo.lock"
sed "s|directory = \"../vendor\"|directory = \"$work/vendor\"|" cargo-config > "$CARGO_HOME/config.toml"
grep -F "$work/vendor" "$CARGO_HOME/config.toml"
export CARGO_NET_OFFLINE=true CARGO_FLAGS=--locked CARGO_BUILD_JOBS=2 DMAKE_MAX_JOBS=2
phase_start SDK
export SYSINC=$work/sdk DDI_MAPFILE=$work/ddi.mapfile
mkdir "$SYSINC"
if [[ $stage = A0-* || $stage = R4-R* || $stage = R[567]-R* || $stage = R10-K0[12] ]]; then
    cp -R /usr/include/. "$SYSINC/"
    export GPU_PROVIDER_ROOT=/
else
    test -f "$C/target-sdk.sh"
    . "$C/target-sdk.sh"
fi
if [[ ! -f $SYSINC/drm/drm.h ]]; then
    mkdir -p "$SYSINC/drm"
    cp "$work"/headers/*.h "$SYSINC/drm/"
fi
cp "$DDI_MAPFILE" "$E/effective-ddi.mapfile"
printf '%s\n' "$GPU_PROVIDER_ROOT" > "$E/provider-root.txt"
cd "$work/drm"
export CODEMGR_WS=$PWD ROOT=$PWD/proto/root_i386 PKGREPO=$PWD/packages/i386/nightly/repo.redist CARGO_TARGET_DIR=$PWD/target
. ./myenv.sh
test "$ROOT" = "$work/drm/proto/root_i386"
test "$PKGREPO" = "$work/drm/packages/i386/nightly/repo.redist"
test ! -e "$ROOT" && test ! -e "$PKGREPO" || exit 32
python3 "$C/verify.py" "$work/original.sha256" > "$E/source-before.txt"
for t in setup install check lint package; do
    step "$t" /usr/bin/dmake "$t"
done
phase_start unchanged
python3 "$C/verify.py" "$work/original.sha256" > "$E/source-after.txt"
step packages-list pkgrepo -s "$PKGREPO" list
phase_start layouts
supplement=0
if [[ $stage = R[67]-R* || $stage = R10-K0[12] ]]; then
    step type-contract python3 -Bu "$Q6/sdk.py" ddi
    step stack-inventory python3 -Bu "$Q6/sdk.py" stack "$E/stack.json"
    if [[ $stage != R6-R01 ]]; then
        step staged-clients python3 -Bu "$Q6/clients.py" "$E"
    fi
fi
step ddi-abi python3 "$C/abi_layout.py" "$E" "$work" || supplement=$?
u=usr/src/tools/uapi
step uapi-c "$CC" -m64 -I"$u/include" -I"$SYSINC/drm" -I"$SYSINC" "$u/drm_layout.c" -o "$work/drm-layout"
"$work/drm-layout" > "$E/uapi-gcc.out"
# Upstream README "Checks" uses three independent C programs.
for v in 1 2; do
    step "virtgpu-v$v" "$CC" -m64 "-DV$v" -I"$C/v$v" -I"$SYSINC/drm" -I"$SYSINC" \
        "$u/virtgpu_compat_layout.c" -o "$work/virtgpu-layout-$v"
    "$work/virtgpu-layout-$v" >> "$E/uapi-gcc.out"
done
step uapi-rust cargo +1.97.1 run --offline --locked -p xtask -- uapi-check "$E/uapi-gcc.out" || supplement=$?
step facade-rust cargo +1.97.1 run --offline --locked -p xtask -- facade-check target/check/facade-gcc.out || supplement=$?
# check.sh uses system defaults for the facade fixture. Recompile the
# fixture with only the selected SDK for the target qualification.
if [[ $stage = A1-* || $stage = N4-R* ]]; then
    step facade-sdk "$CC" -m64 -D_KERNEL -std=gnu99 -nostdinc -I"$PWD/usr/src/uts/common" \
        -I"$SYSINC" -MD -MF "$E/facade-sdk.d" -S -o "$work/facade.s" usr/src/tools/facade/facade_layout.c
    sed -n 's/^.*@@ //p' "$work/facade.s" | tr -d '"' > "$E/facade-sdk.out"
    step facade-sdk-rust cargo +1.97.1 run --offline --locked -p xtask -- facade-check "$E/facade-sdk.out"
fi
if [[ $stage = N4-R* ]]; then
    step sdk-proof python3 -B "$Q/sdk_proof.py" "$GPU_PROVIDER_ROOT" "$E" \
        "$work/vendor/illumos-kernel-private-sys-0.0.1/src/specfs.rs" || supplement=$?
    step gate-check python3 -B "$Q/gate_check.py" "$work/gate/usr/src/uts" || supplement=$?
    step call-abi "$CC" -m64 -D_KERNEL -D_SYSCALL32 -D__EXTENSIONS__ -std=gnu11 -O2 \
        -ffreestanding -mcmodel=kernel -mno-red-zone -fno-pie -fno-pic -mno-80387 \
        -mno-mmx -mno-sse -mno-sse2 -mno-avx -nostdinc -I"$SYSINC" -MD -MF "$E/call.d" \
        -S "$Q/call_abi.c" -o "$E/call.s" || supplement=$?
    for sym in specfind makespecvp; do grep -F "$sym" "$E/call.s" || supplement=$?; done
fi
if [[ $stage = R4-R* || $stage = R[567]-R* || $stage = R10-K0[12] ]]; then
    step padding-tests python3 -B "$Q/test_padding.py" -v || supplement=$?
    step padding-proof python3 -B "$Q/ctf_padding.py" "$E" || supplement=$?
    step version-tests python3 -B "$Q/test_version.py" -v || supplement=$?
    step version-proof python3 -B "$Q/version_probe.py" "$E" || supplement=$?
fi
if ((supplement)); then phase_start supplemental-failure; exit "$supplement"; fi
if [[ $stage = R[567]-R* || $stage = R10-K0[12] ]]; then
    step isolated-link python3 -Bu "$Q5/native.py" "$work/drm" "$W" "$work/isolated"
    step recheck-tree python3 "$C/verify.py" "$work/original.sha256" > "$E/source-after-isolated.txt"
fi
if [[ $stage = R7-R* ]]; then
    Q7=$W/gpu-n150/run007
    step batch-lifetime python3 -B -m unittest discover -s "$Q7" -p test_batch.py -v
    step components python3 -Bu "$Q7/components.py" "$work/components" "$E"
fi
if [[ $stage = R10-K0[12] ]]; then
    step batch-lifetime python3 -B -m unittest discover -s "$W/gpu-n150/run007" -p test_batch.py -v
    pkg list -Hv > "$E/packages-after.txt"
    step packages-unchanged cmp "$E/packages-before.txt" "$E/packages-after.txt"
fi
phase_start complete
