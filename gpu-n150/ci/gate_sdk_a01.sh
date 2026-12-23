#!/usr/bin/bash
# Build exactly one pinned non-DEBUG OpenIndiana target SDK in a private proto.
# Source this file from guest_a01.sh after extracting gpu-inputs.tar.
set -Eeuo pipefail

work=$1
E=$2
input=$work/input
gate=$input/gate
sdk=$work/sdk
provider=$gate/proto/root_i386
expected_gate=c893fd03ad8b8be59f62b9f3a1573835ff5b1b67
expected_tree=9d4100ed5e07833d4ccabb21341749c11dbfb6ee
expected_map=3a0f12db6967fad72feaef4f7b7117a86d889461abeae93f39f7116ec7f6a75b
created_links=()
created_dirs=()

cleanup_ephemeral_perl_links() {
    local p d
    for p in "${created_links[@]:-}"; do
        # Remove only a symlink created by this invocation and still pointing to ../perl.
        if [[ -L $p && $(readlink "$p") == ../perl ]]; then
            rm -f -- "$p"
        fi
    done
    for ((i=${#created_dirs[@]}-1; i>=0; i--)); do
        rmdir -- "${created_dirs[$i]}" 2>/dev/null || true
    done
}

phase() {
    printf '%s\t%s\n' "$1" "$(date -u +%FT%TZ)" | tee -a "$E/timeline.tsv"
}
run_gate() {
    local label=$1 command=$2 rc=0
    phase "$label"
    printf '%s\n' "$command" > "$E/$label.command"
    /usr/bin/env -i HOME="$work/home" USER=root LOGNAME=root SHELL=/usr/bin/ksh93 \
        LC_ALL=C PATH=/opt/onbld/bin:/usr/bin:/usr/sbin:/usr/gnu/bin \
        CODEMGR_WS="$gate" GATE="$gate" \
        /usr/bin/ksh93 "$gate/usr/src/tools/scripts/bldenv" +d -t "$work/gate.env" "$command" \
        > "$E/$label.stdout" 2> "$E/$label.stderr" || rc=$?
    printf '%s\t%s\n' "$label" "$rc" >> "$E/steps.tsv"
    cat "$E/$label.stdout"
    cat "$E/$label.stderr" >&2
    return "$rc"
}

[[ ! -e $provider ]] || { echo "Refusing to reuse an existing SDK proto: $provider" >&2; exit 31; }
test "$(git -C "$gate" rev-parse HEAD)" = "$expected_gate"
test "$(git -C "$gate" rev-parse HEAD^{tree})" = "$expected_tree"
test "$(sha256sum "$gate/usr/src/uts/common/mapfiles/ddi.mapfile" | awk '{print $1}')" = "$expected_map"
git -C "$gate" diff --exit-code HEAD -- > "$E/gate-before.diff"

test -x /usr/gcc/10/bin/gcc
test "$(/usr/gcc/14/bin/gcc -dumpfullversion)" = 14.3.0
/usr/gcc/10/bin/gcc --version > "$E/compiler-gate.txt"
/usr/gcc/14/bin/gcc --version > "$E/compiler-driver.txt"
grep -Fq 'gcc (OpenIndiana 10.5.0-oi-3) 10.5.0' "$E/compiler-gate.txt" || {
    echo "Unexpected Gate bootstrap compiler; expected GCC 10.5.0-oi-3" >&2; exit 33;
}
/usr/bin/dmake -V > "$E/dmake-version.txt" 2>&1 || true

# N4's proven recipe needs two architecture-specific Perl paths. Create only missing
# temporary symlinks in this disposable guest and remove them on every exit path.
test -f /usr/perl5/5.42/lib/i86pc-solaris-thread-multi-64/CORE/EXTERN.h
perl_base=/usr/perl5/5.42/bin
if [[ ! -d $perl_base ]]; then
    mkdir -p "$perl_base"
    created_dirs+=("$perl_base")
fi
for arch in amd64 i386; do
    bindir=$perl_base/$arch
    if [[ ! -d $bindir ]]; then
        mkdir -p "$bindir"
        created_dirs+=("$bindir")
    fi
    perl_link=$bindir/perl
    if [[ ! -e $perl_link && ! -L $perl_link ]]; then
        ln -s ../perl "$perl_link"
        created_links+=("$perl_link")
    else
        test -x "$perl_link" || { echo "Unexpected Perl path: $perl_link" >&2; exit 32; }
    fi
done

cat > "$work/gate.env" <<'ENV'
. "$CODEMGR_WS/usr/src/tools/env/illumos.sh"
export VERSION=illumos-c893fd03ad8b8be59f62b9f3a1573835ff5b1b67
export PERL_VERSION=5.42 PERL_PKGVERS=-542 PERL_VARIANT=-thread-multi
export BUILDPERL32='#' DMAKE_MAX_JOBS=2 MAKEFLAGS=e
export BUILDVERSION_EXEC='git describe --always --all --long --dirty'
ENV
cp "$work/gate.env" "$E/gate.env"
export CODEMGR_WS=$gate GATE=$gate
export HOME=$work/home LOGNAME=root USER=root
export SHELL=/usr/bin/ksh93

run_gate gate-bootstrap 'cd "$SRC/tools" && /usr/bin/dmake -m parallel -j 2 TARGET=install bootstrap'
run_gate gate-setup 'cd "$SRC" && /usr/bin/dmake -m parallel -j 2 setup'
run_gate gate-uts 'test "$ROOT" = "$CODEMGR_WS/proto/root_i386" && cd "$SRC/uts" && /usr/bin/dmake -m parallel -j 2 install'

# Prove the same build flavour used for both A0 and A1.
for label in gate-setup gate-uts; do
    grep -Fq 'Build type   is  non-DEBUG' "$E/$label.stdout"
done
echo non-DEBUG > "$E/gate-mode.txt"
git -C "$gate" diff --exit-code HEAD -- > "$E/gate-after.diff"
# Record generated Gate headers that do not exist in the pinned source tree.
python3 - "$gate" "$E/gate-generated.sha256" <<'GATEGENERATED'
import hashlib, pathlib, subprocess, sys
root=pathlib.Path(sys.argv[1]); out=pathlib.Path(sys.argv[2])
tracked=set(subprocess.check_output(['git','-C',str(root),'ls-files','-z']).decode().split('\0'))
rows=[]
for p in sorted((root/'usr/src/uts').rglob('*')):
    if not p.is_file() or p.suffix not in ('.h','.inc'):
        continue
    rel=p.relative_to(root).as_posix()
    if rel in tracked:
        continue
    rows.append(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+rel)
if not rows:
    raise SystemExit('no generated Gate headers were found; cannot prove generated SDK inputs')
out.write_text('\n'.join(rows)+'\n')
print('Gate generated header inventory',len(rows))
GATEGENERATED
for f in usr/include/sys/ddi.h usr/include/sys/sunddi.h usr/include/sys/conf.h \
    platform/i86pc/kernel/amd64/unix kernel/amd64/genunix kernel/fs/amd64/specfs \
    platform/i86pc/kernel/misc/amd64/gfx_private; do
    test -s "$provider/$f" || { echo "Missing SDK provider: $f" >&2; exit 35; }
done
for f in \
    platform/i86pc/kernel/amd64/unix \
    kernel/amd64/genunix \
    kernel/fs/amd64/specfs \
    platform/i86pc/kernel/misc/amd64/gfx_private; do
    sha256sum "$provider/$f"
done > "$E/sdk-provider-sha256.txt"

# Clone one immutable sysroot for the two independent source trees.
mkdir -p "$sdk/drm"
cp -R "$provider/usr/include/." "$sdk/"
for h in "$input"/headers/*.h; do
    name=${h##*/}
    target=$sdk/drm/$name
    mkdir -p "$sdk/drm"
    if [[ -e $target ]]; then
        cmp -s "$h" "$target" || { echo "Pinned DRM header conflicts with gate SDK: $name" >&2; exit 36; }
    else
        cp "$h" "$target"
    fi
done

# Record exact SDK file hashes once. Both builds consume this same directory.
python3 - "$sdk" "$E/sdk-files.sha256" <<'PY'
import hashlib, pathlib, sys
root=pathlib.Path(sys.argv[1]); out=pathlib.Path(sys.argv[2])
rows=[]
for p in sorted(x for x in root.rglob('*') if x.is_file()):
    rows.append(hashlib.sha256(p.read_bytes()).hexdigest()+"  "+p.relative_to(root).as_posix())
out.write_text("\n".join(rows)+"\n")
PY
printf '%s\n' "$expected_gate" > "$E/sdk-gate-commit.txt"
printf '%s\n' "$expected_tree" > "$E/sdk-gate-tree.txt"
printf '%s\n' "$expected_map" > "$E/sdk-ddi-map-sha256.txt"
echo "Target SDK generated once: non-DEBUG c893fd03; reused read-only for A0 and A1."
cleanup_ephemeral_perl_links
created_links=()
created_dirs=()
