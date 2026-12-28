#!/usr/bin/env bash
# Linux amd64 host only. No driver build, no window, no hardware runner.
set -euo pipefail
export LC_ALL=C
[[ $# -ge 1 && $# -le 3 && $(uname -sm) == 'Linux x86_64' ]]
here=$(dirname "$(realpath "$0")")
old=$(realpath "$here/../../tl10/first")
out=$(realpath -m "$1")
if [[ $# -ge 2 ]]; then candidate=$(realpath "$2"); fi
if [[ $# == 3 ]]; then SDK=$(realpath "$3"); fi
mkdir "$out"
mkdir "$out/tl11"
ln -s "$(realpath "$here/../../tl06")" "$out/tl06"
src="$out/tl11/first"
cp -R "$old" "$src"
cd "$src"
patch --batch --fuzz=0 -p1 < "$here/first.diff"
python3 -IB "$here/controls.py" "$old" "$src" "$out/cpu"
bash "$here/drift.sh" "$out/cpu/tl10/first" "$out/before" -DBEFORE
bash "$here/drift.sh" "$out/cpu/tl11/first" "$out/after"
bash "$out/cpu/tl11/first/check.sh" "$out/control"
# A malformed grant followed by a duplicate call used to lose both errors.
sed '/^    assert(first_check(.*FIRST_SPENT/a\
    assert(!valid_id(\&r.id) \&\& r.primary==FIRST_SPENT \&\& !r.cleanup); puts("TL10 lost original id, primary and cleanup.");' \
    "$old/checks.c" > "$out/retry.c"
cc=(gcc -std=gnu11 -Wall -Wextra -Werror -O2 -DCHECK3_QUALIFICATION -I../../tl06/display/rotate)
gl=(-l:libEGL.so.1 -l:libGLESv2.so.2)
# Prove the CPU harness did not change a single byte of the real client.
"${cc[@]}" -c first.c -o "$out/strict.o"
cmp "$out/strict.o" "$out/control/client.o"
"${cc[@]}" -I"$old" -DMALFORMED "$out/retry.c" "$old/first.c" "${gl[@]}" -o "$out/retry"
"$out/retry"
# Inspect the actual client, never link tests into the artifact.
nm -u "$out/control/client.o" | awk '$2 ~ /^first_/ {print $2}' | sort > "$out/imports"
printf '%s\n' first_npe_begin first_iris_bind first_iris_submission first_rcs_retired first_npe_end | sort > "$out/expected"
cmp "$out/imports" "$out/expected"
if "${cc[@]}" -fPIC -shared -Wl,-z,defs first.c "${gl[@]}" -o "$out/qualification.so" 2>"$out/link.log"; then
    echo 'Unexpected hardware link' >&2
    exit 1
fi
awk '/undefined reference to/ {print substr($NF,2,length($NF)-2)}' "$out/link.log" | sort -u > "$out/missing"
cmp "$out/missing" "$out/expected"
objdump -dr "$out/control/client.o" | grep -E 'PLT32.*(first_|glDispatchCompute|glFenceSync|glFlush|glClientWaitSync|glMapBufferRange)' > "$out/calls"
cat "$out/calls"
if [[ $# -ge 2 ]]; then
    t=$candidate
    for a in A0 A1; do
        pci="$t/$a/usr/src/uts/common/io/linuxkpi/src/lkpi_pci.c"
        req="$t/$a/usr/src/contrib/linux/drivers/gpu/drm/i915/i915_request.c"
        grep -E '^lkpi_pci_stop_begin\(' "$pci"
        grep -E '^bool i915_request_retire\(' "$req"
        sha256sum "$pci" "$req"
    done
    npe="$t/gate/usr/src/uts/i86pc/io/pciex/npe.c"
    grep -E '^npe_display_transfer\(' "$npe"
    sha256sum "$npe"
    # Scan only production platform sources. Refusal-only tests stay separate.
    rc=0
    grep -rwnF --include='*.c' --include='*.h' --include='*.rs' -f "$out/imports" \
        "$t/gate" "$t/A0" "$t/A1" > "$out/platform-matches" || rc=$?
    [[ $rc == 1 ]] || { cat "$out/platform-matches"; exit 1; }
fi
if [[ $# == 3 ]]; then
    bash "$SDK/sdk.sh" "$src" "$out/sdk"
    cmp "$out/control/client.o" "$out/sdk/sdk.o"
fi
sha256sum "$here/first.diff" "$out/control/client.o"
bash "$here/transport.sh" "$src" "$out/transport"
bash "$here/capture.sh" "$src" "$out/capture"
echo "Client CPU regressions and five-provider link complete. Hardware HOLD."
