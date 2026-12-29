#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
export LC_ALL=C
here=$(dirname "$(realpath "$0")")
root=$(realpath "${1:?paired A0 or A1}")
sdk=$(realpath "${2:?illumos headers}")
run=$(realpath "$here/../..")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
dir=usr/src/contrib/linux/drivers/gpu/drm/i915
unit="$dir/i915_driver.c"
mkdir -p "$dir"
cp "$root/$unit" "$unit"
if [[ -f "$root/$dir/i915n_adln_runtime.h" ]]; then
    cp "$root/$dir/i915n_adln_runtime.h" "$dir/"
fi
if git apply -R --check "$here/runtime.diff" 2>/dev/null; then
    git apply -R "$here/runtime.diff"
fi
cp "$unit" before.c
git apply --whitespace=error-all "$here/runtime.diff"
cp "$unit" after.c
git apply -R "$here/runtime.diff"
cmp before.c "$unit"
git apply --whitespace=error-all "$here/runtime.diff"
cat >cc <<'CC'
#!/bin/bash
exec gcc -ffunction-sections -fdata-sections -I"$PWD" -I"$PWD/usr/src/contrib/linux/drivers/gpu/drm/i915" -ffile-prefix-map="$PWD"=/test "$@"
CC
chmod +x cc
compile() {
    CC="$PWD/cc" bash "$run/tl11/linux/compile.sh" "$root" "$sdk" "$mode" "$1" "$2" i915 "$profile" > cc.log 2>&1 ||
        { grep -B2 -A3 'error:' cc.log | tail -28; exit 1; }
}
mode=headless profile=paired
compile "$root/$dir/intel_device_info.c" info.o
compile "$root/$dir/intel_step.c" step.o
for stage in before after; do
    cp "$stage.c" "$unit"
    sed -n '/^static int i915n_private_prepare(/,/^#endif$/{ /^#endif$/!p; }' "$unit" > prefix.inc
    grep -q '^i915n_adln_preflight(' prefix.inc
    compile "$here/runtime.c" matrix.o
    gcc -Wall -Wextra -Werror -Wl,--gc-sections -no-pie matrix.o info.o step.o "$here/runner.c" -o cases
    if [[ $stage == before ]]; then
        ./cases 0
        echo 'BEFORE preflight: step NONE, 8 inconsistent inputs not checked. Guard still refuses Gen12.'
    else
        ./cases 1
        echo 'AFTER preflight: ADL-N 46D4 graphics/media IP 12, A0/A0. 8 table and 3 final epoch refusals.'
    fi
done
for mode in headless display; do
    for profile in paired stock; do
        for stage in before after; do
            cp "$stage.c" "$unit"
            compile "$PWD/$unit" "$stage.o"
        done
        if [[ $mode == headless && $profile == paired ]]; then
            nm after.o | grep ' t i915n_adln_runtime'
            if cmp -s before.o after.o; then exit 1; fi
        else
            cmp before.o after.o
            echo "$mode $profile identical driver objects"
        fi
    done
done
echo 'Linux CPU. No device, MMIO, CLAIM or GT activation.'
