#!/usr/bin/bash
# Sourced in A1 DEBUG and N4 non-DEBUG guests. Use the pinned gate's bootstrap and setup
# rules, then the kernel's own install target into its private proto.
gate=$work/gate
export GPU_PROVIDER_ROOT=$gate/proto/root_i386
export DDI_MAPFILE=$gate/usr/src/uts/common/mapfiles/ddi.mapfile
target=c893fd03ad8b8be59f62b9f3a1573835ff5b1b67
cd "$gate"
printf 'gate=%s\n' "$(git rev-parse HEAD)" > "$E/gate-origin.txt"
test "$(git rev-parse HEAD)" = "$target"
test "$(git rev-parse HEAD^{tree})" = 9d4100ed5e07833d4ccabb21341749c11dbfb6ee
test ! -e "$GPU_PROVIDER_ROOT"
git diff --exit-code HEAD -- > "$E/gate-before.diff"
df -h . | tee "$E/sdk-disk.txt"
/usr/gcc/10/bin/gcc --version > "$E/compiler-gate.txt"
test -f /usr/perl5/5.42/lib/i86pc-solaris-thread-multi-64/CORE/EXTERN.h
for arch in amd64 i386; do
    bindir=/usr/perl5/5.42/bin/$arch
    if [[ ! -e $bindir/perl ]]; then
        mkdir -p "$bindir"
        ln -s ../perl "$bindir/perl"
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
gate_build() {
    local rc=0
    phase_start "$1"
    /usr/bin/env -i HOME="$HOME" USER=root LOGNAME=root SHELL=/usr/bin/ksh93 \
        LC_ALL=C PATH=/opt/onbld/bin:/usr/bin:/usr/sbin:/usr/gnu/bin \
        CODEMGR_WS="$gate" GATE="$gate" \
        /usr/bin/ksh93 "$gate/usr/src/tools/scripts/bldenv" "$2" -t "$work/gate.env" \
        'test "$ROOT" = "$CODEMGR_WS/proto/root_i386" && '"$3" \
        > "$E/$1.log" 2>&1 || rc=$?
    printf '%s\t%s\n' "$1" "$rc" >> "$E/steps.tsv"
    tail -25 "$E/$1.log"
    df -h . >> "$E/sdk-disk.txt"
    return "$rc"
}
gate_build gate-bootstrap +d 'cd "$SRC/tools" && /usr/bin/dmake -m parallel -j 2 TARGET=install bootstrap'
gate_mode=-d
if [[ $stage = N4-R* ]]; then
    gate_mode=+d
    git grep -nw alloc_pages -- usr/src/uts/common/vm/vm_page.c > "$E/gate-pages.txt"
    git grep -nw VM_STATS -- usr/src/uts/common/vm/page.h >> "$E/gate-pages.txt"
fi
gate_build gate-setup "$gate_mode" 'cd "$SRC" && /usr/bin/dmake -m parallel -j 2 setup'
gate_build gate-uts "$gate_mode" 'cd "$SRC/uts" && /usr/bin/dmake -m parallel -j 2 install'
phase_start verify-sdk
if [[ $stage = N4-R* ]]; then
    for log in gate-setup gate-uts; do
        test "$(head -1 "$E/$log.log")" = 'Build type   is  non-DEBUG'
    done
    echo non-DEBUG > "$E/gate-mode.txt"
fi
git diff --exit-code HEAD -- > "$E/gate-after.diff"
for f in usr/include/sys/ddi.h usr/include/sys/sunddi.h usr/include/sys/conf.h \
    platform/i86pc/kernel/amd64/unix kernel/amd64/genunix kernel/fs/amd64/specfs; do
    test -s "$GPU_PROVIDER_ROOT/$f" || { echo "Target proto missing $f"; exit 35; }
done
cp -R "$GPU_PROVIDER_ROOT/usr/include/." "$SYSINC/"
df -h . >> "$E/sdk-disk.txt"
cd "$work"
