#!/usr/bin/bash
# One disposable OI guest: one non-DEBUG target SDK, then A0 followed by A1.
# No IPS/package/module install, device registration, probe, attach, MMIO or GPU access.
set -Eeuo pipefail
export LC_ALL=C
export PATH=/usr/gcc/14/bin:/opt/onbld/bin/i386:/opt/onbld/bin:/usr/bin:/usr/sbin:/usr/gnu/bin
W=$GITHUB_WORKSPACE
E=$W/evidence
O=$W/outputs
C=$W/gpu-n150/ci
work=/var/tmp/oi-gpu-a01
phase=bootstrap
mkdir -p "$E" "$O"
exec > >(tee -a "$E/guest-a01.log") 2>&1

finish() {
    rc=$?
    trap - EXIT
    set +e
    if declare -F cleanup_ephemeral_perl_links >/dev/null 2>&1; then
        cleanup_ephemeral_perl_links || true
    fi
    printf '%s\t%s\t%s\n' "$phase" "$rc" "$(date -u +%FT%TZ)" > "$E/guest-a01.exit"
    if [[ -d $work/input/pair ]]; then
        python3 "$C/collect_a01.py" "$work" "$W" > "$E/collect-a01.log" 2>&1
        cr=$?
        printf '%s\n' "$cr" > "$E/collect-a01.exit"
        if (( cr && !rc )); then rc=$cr; fi
    fi
    if (( rc == 0 )); then
        printf 'PASS\n' > "$E/GUEST-A01-STATUS.txt"
    else
        printf 'FAIL\t%s\t%s\n' "$phase" "$rc" > "$E/GUEST-A01-STATUS.txt"
    fi
    echo "guest A0/A1 final rc=$rc phase=$phase"
    exit "$rc"
}
trap finish EXIT

phase_start() {
    phase=$1
    printf '%s\t%s\n' "$phase" "$(date -u +%FT%TZ)" | tee -a "$E/timeline-a01.tsv"
}
step() {
    local name=$1 rc=0
    shift
    phase_start "$name"
    printf '%q ' "$@" > "$E/$name.command"
    printf '\n' >> "$E/$name.command"
    "$@" > "$E/$name.stdout" 2> "$E/$name.stderr" || rc=$?
    printf '%s\t%s\n' "$name" "$rc" >> "$E/steps-a01.tsv"
    cat "$E/$name.stdout"
    cat "$E/$name.stderr" >&2
    return "$rc"
}

phase_start guest-identity
test "$(uname -s)" = SunOS
test "$(isainfo -k)" = amd64
grep -q OpenIndiana /etc/release
{
    uname -srvmp
    cat /etc/release
    cat /etc/versions/build
    isainfo -kv
    psrinfo
    prtconf | grep 'Memory size' || :
    df -h .
    swap -s
} > "$E/guest-a01.txt" 2>&1
cat "$E/guest-a01.txt"
pkg list -Hv > "$E/packages-before-a01.txt"
pkg list -Hv developer/build/gnu-make developer/versioning/git shell/ksh93 runtime/perl-542 \
    > "$E/packages-required-a01.txt"
for t in /usr/bin/dmake /usr/bin/ld /usr/bin/git /usr/gcc/14/bin/gcc /usr/gcc/10/bin/gcc \
    /usr/gnu/bin/make /usr/gnu/bin/tar /usr/gnu/bin/nm /opt/onbld/bin/i386/ctfconvert \
    /opt/onbld/bin/i386/ctfmerge /opt/onbld/bin/i386/ctfdump elfdump readelf python3 sha256sum; do
    command -v "$t" >/dev/null || { echo "Missing target tool: $t" >&2; exit 14; }
done
# The verified AnyVM builder 2.1.6 launcher uses the pinned 202610-build image
# with the historical, qualified onbld FMRI 23356. Do not invoke the stock
# vmactions launcher (builder 2.1.5), which resolves a different image snapshot.
# The illumos-gate target SDK remains independently pinned to c893fd03ad.
ONBLD_FMRI_PREFIX='developer/build/onbld@0.5.11-2026.0.0.23356:'
grep -Fq "$ONBLD_FMRI_PREFIX" "$E/packages-before-a01.txt"
printf '%s\n' "$ONBLD_FMRI_PREFIX" > "$E/onbld-package.expected"
pkg info developer/build/onbld > "$E/onbld-package-info.txt"
test "$(/usr/gcc/14/bin/gcc -dumpfullversion)" = 14.3.0
{
    printf 'running_kernel='
    uname -srvmp
    printf '\nOpenIndiana release:\n'
    cat /etc/release
    printf '\nONBld package:\n'
    pkg list -Hv developer/build/onbld
    printf '\nGCC 14:\n'
    /usr/gcc/14/bin/gcc --version
    printf '\nGCC 10:\n'
    /usr/gcc/10/bin/gcc --version
    printf '\ndmake:\n'
    /usr/bin/dmake -V 2>&1 || :
    printf '\nlinker:\n'
    /usr/bin/ld -V 2>&1 || :
} > "$E/guest-build-tools.txt" 2>&1
: > "$E/guest-build-tools.sha256"
for t in /usr/bin/dmake /usr/bin/ld /usr/bin/git /usr/gcc/14/bin/gcc /usr/gcc/10/bin/gcc \
    /usr/gnu/bin/make /usr/gnu/bin/tar /usr/gnu/bin/nm /opt/onbld/bin/i386/ctfconvert \
    /opt/onbld/bin/i386/ctfmerge /opt/onbld/bin/i386/ctfdump elfdump readelf python3 sha256sum; do
    resolved=$(command -v "$t")
    sha256sum "$resolved" >> "$E/guest-build-tools.sha256"
done

phase_start transfer
rm -rf "$work"
mkdir -m 700 -p "$work"
cp "$W/gpu-inputs.tar" "$work/"
cd "$work"
python3 "$C/verify.py" "$E/transfer.sha256"
/usr/gnu/bin/tar --no-same-owner -xf "$work/gpu-inputs.tar" -C "$work"
rm -f "$work/gpu-inputs.tar"
# Verify every source byte in both pair exports before running any build tool.
python3 - "$work/input/pair" <<'PY'
import hashlib, pathlib, sys
root=pathlib.Path(sys.argv[1])
for label in ('A0','A1'):
    manifest=root/(label+'.sha256')
    if not manifest.is_file(): raise SystemExit('missing '+label+' manifest')
    seen=set()
    for line in manifest.read_text().splitlines():
        digest, rel=line.split('  ',1)
        p=root/label/rel
        if not p.is_file() or p.is_symlink(): raise SystemExit('missing/non-regular '+label+'/'+rel)
        h=hashlib.sha256(p.read_bytes()).hexdigest()
        if h != digest: raise SystemExit('hash mismatch '+label+'/'+rel)
        seen.add(rel)
    files={p.relative_to(root/label).as_posix() for p in (root/label).rglob('*') if p.is_file()}
    if files != seen: raise SystemExit('extra/missing paths in '+label)
    print(label, len(seen), 'files verified')
PY
ln -s "$work/input/vendor" "$work/vendor"

phase_start toolchain
export HOME=$work/home RUSTUP_HOME=$work/rustup CARGO_HOME=$work/cargo
mkdir -p "$HOME" "$RUSTUP_HOME" "$CARGO_HOME"
export PATH="$CARGO_HOME/bin:$PATH"
export CC=/usr/gcc/14/bin/gcc LD=/usr/bin/ld
{
    for name in libgcc_s.so.1 libssp.so.0 libstdc++.so.6; do "$CC" -m64 -print-file-name="$name"; done
    find /usr/gcc -name libgcc_s.so.1 -o -name libssp.so.0 -o -name libstdc++.so.6
} > "$E/runtime-files-a01.txt"
runtime=$(python3 - "$E/runtime-files-a01.txt" <<'PY'
from pathlib import Path
import sys
out=[]
for s in Path(sys.argv[1]).read_text().splitlines():
 p=Path(s)
 if p.is_absolute() and p.is_file():
  with p.open('rb') as f:
   if f.read(5)==b'\x7fELF\x02' and str(p.parent.resolve()) not in out: out.append(str(p.parent.resolve()))
print(':'.join(out))
PY
)
test -n "$runtime"
export LD_LIBRARY_PATH_64="$runtime"
chmod 0755 "$work/input/rustup-init"
/usr/bin/ldd "$work/input/rustup-init" > "$E/ldd-rustup-a01.txt" 2>&1
grep -iq 'not found' "$E/ldd-rustup-a01.txt" && exit 15
"$work/input/rustup-init" -y --profile minimal --no-modify-path --default-toolchain none
export RUSTUP_AUTO_INSTALL=0 RUST_TOOLCHAIN=nightly-2026-04-16
for group in stable nightly; do
    version=1.97.1
    [[ $group == nightly ]] && version=$RUST_TOOLCHAIN
    dest="$RUSTUP_HOME/toolchains/$version-x86_64-unknown-illumos"
    mkdir -p "$dest"
    for package in "$work/input"/"$group"/*.tar.xz; do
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
    rustup run 1.97.1 rustc -Vv
    cargo +1.97.1 -Vv
    rustup run "$RUST_TOOLCHAIN" rustc -Vv
    cargo +"$RUST_TOOLCHAIN" -Vv
} > "$E/toolchain-a01.txt" 2>&1
test "$("$CC" -dumpfullversion)" = 14.3.0
grep -Fq '8bab26f4f' "$E/toolchain-a01.txt"
grep -Fq 'e8e4541ff' "$E/toolchain-a01.txt"
test -f "$RUSTUP_HOME/toolchains/$RUST_TOOLCHAIN-x86_64-unknown-illumos/lib/rustlib/src/rust/library/core/src/lib.rs"
cmp "$work/input/build-std.lock" \
    "$RUSTUP_HOME/toolchains/$RUST_TOOLCHAIN-x86_64-unknown-illumos/lib/rustlib/src/rust/library/Cargo.lock"

sed "s|directory = \"../vendor\"|directory = \"$work/input/vendor\"|" \
    "$work/input/cargo-config" > "$CARGO_HOME/config.toml"
grep -F "$work/input/vendor" "$CARGO_HOME/config.toml"
export CARGO_NET_OFFLINE=true CARGO_FLAGS=--locked CARGO_BUILD_JOBS=2 DMAKE_MAX_JOBS=2

phase_start shared-target-sdk
. "$C/gate_sdk_a01.sh" "$work" "$E"
export SYSINC=$work/sdk DDI_MAPFILE=$work/input/gate/usr/src/uts/common/mapfiles/ddi.mapfile
export GPU_PROVIDER_ROOT=$work/input/gate/proto/root_i386

# Same target SDK, C headers, mapfile and provider ELF are used in both pair members.
phase_start abi-layout
mkdir -p "$E/abi-layout"
cd "$work/input/pair/A0"
step ddi-abi-layout python3 "$C/abi_layout.py" "$E/abi-layout" "$work"

phase_start uapi-layout
u=usr/src/tools/uapi
step uapi-c "$CC" -m64 -I"$u/include" -I"$SYSINC/drm" -I"$SYSINC" \
    "$u/drm_layout.c" -o "$work/drm-layout"
"$work/drm-layout" > "$E/uapi-gcc.out"
for v in 1 2; do
    step "virtgpu-v$v" "$CC" -m64 "-DV$v" -I"$C/v$v" -I"$SYSINC/drm" -I"$SYSINC" \
        "$u/virtgpu_compat_layout.c" -o "$work/virtgpu-layout-$v"
    "$work/virtgpu-layout-$v" >> "$E/uapi-gcc.out"
done
step uapi-rust cargo +1.97.1 run --offline --locked -p xtask -- uapi-check "$E/uapi-gcc.out"

# Match the pinned illumos-drm check.sh contract: generate the native C facade
# fixture before asking xtask to compare it with Rust layouts.
export REPO=$PWD
. "$REPO/usr/src/uts/common/io/drm/drm_core/ctf/flags.sh"
mkdir -p target/check
read -r -a facade_flags <<< "$FACADE_CHECK_FLAGS"
step facade-c "$CC" "${facade_flags[@]}" -S -o target/check/facade.s usr/src/tools/facade/facade_layout.c
sed -n 's/^.*@@ //p' target/check/facade.s | tr -d '"' > target/check/facade-gcc.out
test -s target/check/facade-gcc.out
step facade-rust cargo +1.97.1 run --offline --locked -p xtask -- facade-check target/check/facade-gcc.out

# Independently compile the facade against the pinned target SDK sysroot.
step facade-sdk "$CC" -m64 -D_KERNEL -std=gnu99 -nostdinc -I"$PWD/usr/src/uts/common" \
    -I"$SYSINC" -MD -MF "$E/facade-sdk.d" -S -o "$work/facade.s" usr/src/tools/facade/facade_layout.c
sed -n 's/^.*@@ //p' "$work/facade.s" | tr -d '"' > "$E/facade-sdk.out"
test -s "$E/facade-sdk.out"
step facade-sdk-rust cargo +1.97.1 run --offline --locked -p xtask -- facade-check "$E/facade-sdk.out"

build_one() {
    local label=$1 src=$work/input/pair/$1 module logdir i915
    phase_start "$label-build-start"
    mkdir -p "$work/out/$label/proto" "$work/out/$label/packages"
    cp "$E/sdk-files.sha256" "$E/${label,,}-sdk-files.sha256"
    export CODEMGR_WS=$src ROOT=$work/out/$label/proto/root_i386
    export CARGO_TARGET_DIR=$work/out/$label/cargo-target
    export PKGREPO=$work/out/$label/packages/repo.redist
    export REPO=$src LINUX=$src/usr/src/contrib/linux
    export VERSION="gpu-run012-a01-${label,,}-f65a9df3"
    export SYSINC=$work/sdk DDI_MAPFILE=$work/input/gate/usr/src/uts/common/mapfiles/ddi.mapfile
    export GPU_PROVIDER_ROOT=$work/input/gate/proto/root_i386
    export CC=/usr/gcc/14/bin/gcc
    export CTFCONVERT=/opt/onbld/bin/i386/ctfconvert
    export CARGO_HOME=$work/cargo CARGO_NET_OFFLINE=true CARGO_FLAGS=--locked
    export RUST_TOOLCHAIN=nightly-2026-04-16 DMAKE_MAX_JOBS=2 CARGO_BUILD_JOBS=2
    mkdir -p "$work/bin" "$E/link-maps/$label"
    export RUN012_REAL_LD=/usr/bin/ld
    export RUN012_LINK_MAP_DIR=$E/link-maps/$label
    export RUN012_LINK_INVOCATIONS=$E/$label-ld-invocations.jsonl
    export LD=$C/ld_capture.py
    . "$src/myenv.sh"
    export PATH="$CARGO_HOME/bin:/usr/gcc/14/bin:/opt/onbld/bin/i386:/opt/onbld/bin:/usr/bin:/usr/sbin:/usr/gnu/bin"
    for module in drm_core linuxkpi drm_helpers drm_kms; do
        cd "$src/usr/src/uts/intel/$module"
        step "$label-$module-setup" /usr/bin/dmake setup
        # Do not use "all" here: Makefile.uts runs a recursive dmake for build-all,
        # and this dmake does not carry the parent COMPILE/DEPFLAGS overrides.
        # setup has already generated the module flags; direct build-all keeps the
        # exact COMPILE.tu and depfile flags in the process that executes recipes.
        step "$label-$module-all" /usr/bin/dmake build-all BUILD_STATE=.build 'COMPILE=$(COMPILE.tu)' 'DEPFLAGS=-MD -MF'
        if [[ $module == linuxkpi ]]; then
            test -s "$src/usr/src/uts/intel/linuxkpi/obj64/linuxkpi.mapfile"
        fi
    done
    i915=$src/usr/src/uts/intel/i915n
    cd "$i915"
    for variant in headless display; do
        display=0
        [[ $variant == display ]] && display=1
        step "$label-i915n-$variant-setup" /usr/bin/dmake setup VARIANT="$variant" DISPLAY="$display"
        # Run the final target directly for the same reason as the shared modules:
        # dependency emission must reach the actual compiler recipe after setup.
        step "$label-i915n-$variant-all" /usr/bin/dmake build-all BUILD_STATE=.build 'COMPILE=$(COMPILE.tu)' 'DEPFLAGS=-MD -MF' VARIANT="$variant" DISPLAY="$display"
        CODEMGR_WS=$src I915_DISPLAY=$display sh "$src/usr/src/tools/build/tus.sh" i915 \
            | LC_ALL=C sort > "$E/$label-$variant.tus"
        expected=158
        [[ $label == A1 ]] && expected=165
        [[ $variant == display ]] && expected=$((expected + 134))
        actual=$(wc -l < "$E/$label-$variant.tus" | tr -d ' ')
        test "$actual" = "$expected"
        out="$i915/${variant}64"
        object_count=$(find "$out/obj" -type f -name '*.o' | wc -l | tr -d ' ')
        test "$object_count" = "$expected"
        printf '%s\t%s\t%s\n' "$label" "$variant" "$object_count" >> "$E/i915-object-counts.tsv"
    done
    # Source manifests are immutable even though native outputs are written beside the sources.
    python3 - "$work/input/pair/$label" "$work/input/pair/$label.sha256" <<'PY'
import hashlib, pathlib, sys
root=pathlib.Path(sys.argv[1]); manifest=pathlib.Path(sys.argv[2])
for line in manifest.read_text().splitlines():
    digest, rel=line.split('  ',1)
    p=root/rel
    if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=digest:
        raise SystemExit('source changed during build: '+rel)
print(root.name,'immutable source manifest PASS')
PY
    local rust_target=$work/out/$label/cargo-target/x86_64-illumos-kmod/release
    local rust_archive=$rust_target/drm_module.a
    local rust_argv=$src/usr/src/uts/intel/drm_core/obj64/drm_core.argv
    local rust_map
    rust_map=$(python3 - "$E/$label-ld-invocations.jsonl" "$src/usr/src/uts/intel/drm_core/obj64/drm_core" <<'RUSTTRACE'
import json, pathlib, sys
log, output = map(pathlib.Path, sys.argv[1:])
rows=[json.loads(line) for line in log.read_text().splitlines() if line.strip()]
hits=[r for r in rows if r.get('output') == str(output)]
if len(hits)!=1 or hits[0].get('returncode') != 0:
    raise SystemExit('expected exactly one successful drm_core link invocation')
print(hits[0]['map'])
RUSTTRACE
)
    step "$label-rust-source-archive-link-trace" python3 -I -B "$C/trace_rust_a01.py" \
        "$label" "$src" "$rust_target" "$rust_archive" "$rust_argv" "$rust_map" \
        "$src/usr/src/uts/intel/drm_core/obj64/drm_core" "$E/$label-rust-trace.json"
    phase_start "$label-build-complete"
}

# A0 must independently pass its in-guest gate before any A1 build command.
build_one A0
step A0-independent-gate python3 -I -B "$C/inspect_a0_guest.py" "$work" "$E"
build_one A1

# Every final module must have exactly one successful Solaris ld -m memory map.
python3 - "$E" <<'MAPCHECK'
import json, pathlib, sys
root=pathlib.Path(sys.argv[1])
for label in ('A0','A1'):
    rows=[json.loads(x) for x in (root/(label+'-ld-invocations.jsonl')).read_text().splitlines() if x.strip()]
    if len(rows) != 6: raise SystemExit(label+': expected exactly six final module link invocations')
    for suffix in ('drm_core','linuxkpi','drm_helpers','drm_kms','headless64/i915n','display64/i915n'):
        hits=[r for r in rows if r.get('returncode')==0 and r.get('output','').endswith('/'+suffix)]
        if len(hits)!=1: raise SystemExit(label+': expected one successful linker map for '+suffix)
        p=pathlib.Path(hits[0]['map'])
        if not p.is_file() or p.stat().st_size==0: raise SystemExit(label+': missing link map '+str(p))
    print(label,'six final module link maps PASS')
MAPCHECK

# Run the pinned ADL-N checker inside OI: it requires the target elfdump,
# which is not present on the Ubuntu Actions host.
phase_start guest-adln-a1-inspection
for variant in headless display; do
    step "adln-$variant" python3 -I -B "$W/gpu-n150/tools/adln_a1_elf.py" \
        --variant "$variant" --plan "$W/gpu-n150/evidence/run012/adln-plan" \
        --base "$work/input/pair/A0/usr/src/uts/intel/i915n/${variant}64" \
        --candidate "$work/input/pair/A1/usr/src/uts/intel/i915n/${variant}64"
done

phase_start guest-static-elf-dumps
# Verify the single SDK was not modified and compare the per-build snapshots.
python3 - "$work/sdk" "$E/sdk-files.sha256" <<'SDK_HASH_CHECK'
import hashlib, pathlib, sys
root=pathlib.Path(sys.argv[1]); rows=[]
for p in sorted(x for x in root.rglob('*') if x.is_file()):
    rows.append(hashlib.sha256(p.read_bytes()).hexdigest()+"  "+p.relative_to(root).as_posix())
actual="\n".join(rows)+"\n"
if actual != pathlib.Path(sys.argv[2]).read_text(): raise SystemExit('shared SDK changed during A0/A1')
print('Shared target SDK remained byte-identical across A0/A1')
SDK_HASH_CHECK
cmp "$E/a0-sdk-files.sha256" "$E/a1-sdk-files.sha256"
pkg list -Hv > "$E/packages-after-a01.txt"
cmp "$E/packages-before-a01.txt" "$E/packages-after-a01.txt"
phase_start guest-a01-complete
