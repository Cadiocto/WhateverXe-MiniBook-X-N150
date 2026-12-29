#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Linux amd64 only. No driver loading, hardware, network or receipt files.
set -euo pipefail
export LC_ALL=C
export ASAN_OPTIONS=${ASAN_OPTIONS:-detect_leaks=0} UBSAN_OPTIONS=halt_on_error=1
here=$(dirname "$(realpath "$0")")
tl11=$(realpath "$here/../../tl11")
src=$(realpath -e "${1:?pass staged A0 or A1}")
i="$src/usr/src/contrib/linux/drivers/gpu/drm/i915"
[[ $(uname -sm) == 'Linux x86_64' && ( $# -le 2 || $# == 4 ) ]]
flags=()
if [[ $# == 4 ]]; then
    old=$(realpath -e "$2")
    new=$(realpath -e "$3")
    six=$(realpath -e "$4")
    flags=(-DTL13_SHAPE)
    if [[ ${CHECK_PRIOR_SG:-0} == 1 ]]; then flags+=(-DPRIOR_SG); fi
    if [[ ${CHECK_PRIOR_IDENTITY:-0} == 1 || ${CHECK_PRIOR_ORIGIN:-0} == 1 ]]; then flags+=(-DPRIOR_IDENTITY); fi
fi
if [[ -n ${CHECK_FD_MODE:-} ]]; then
    [[ $# == 1 && ( $CHECK_FD_MODE == prior || $CHECK_FD_MODE == after ) ]]
    flags+=(-DTEST_FD -D_GNU_SOURCE)
    if [[ $CHECK_FD_MODE == prior ]]; then flags+=(-DPRIOR_FD); fi
fi
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
cd "$t"
mkdir linux
printf 'struct mutex { int held; };\n' >linux/mutex.h
if ! printf '#include <linux/bits.h>\n' | gcc -E -x c - >/dev/null 2>&1; then
    sed -n "/^#ifndef _LINUX_BITS_H$/,/^#endif$/p" "$tl11/first/followup/check.sh" > linux/bits.h
    grep -q '^_Static_assert' linux/bits.h
fi
python3 -IB "$here/build.py" "$i" "$tl11"
cp -R "$tl11/../tl10/first" client
patch -s --batch --fuzz=0 -p1 -d client < "$tl11/first/first.diff"
gcc "${flags[@]}" -std=gnu11 -O1 -g -Wall -Wextra -Werror -fno-omit-frame-pointer -fno-pie -no-pie \
    -fsanitize=address,undefined -fno-sanitize-recover=all -DCHECK3_QUALIFICATION \
    -DCHECK3_LINK_IRIS -Wl,--wrap=ioctl -I. -Iclient -I"$i" \
    -I"$src/usr/src/contrib/linux/include/uapi/drm" \
    "$tl11/first/providers.c" "$here/flow.c" -o flow
if [[ -n ${CHECK_FD_MODE:-} ]]; then
    for test in {alias,reopen,reuse}-{bind,job}; do
        timeout 10s ./flow "$test"
    done
    exit 0
fi
if [[ $# == 4 ]]; then
    python3 -IB "$here/../../tl13/iris/replay.py" "$old" "$new" .
    python3 -IB "$here/../../tl13/iris/reference.py" "$six" .
    cmp "$i/i915n_iris_ref.inc" i915n_iris_ref.inc
    python3 -IB "$here/../../tl13/iris/test_indirect.py" new
    if [[ ${CHECK_PRIOR_ORIGIN:-0} == 1 ]]; then
        for test in {verify,late-id}-{client,holder,both,vm}; do
            timeout 10s ./flow "$test" new
        done
        exit 0
    fi
    if [[ ${CHECK_PRIOR_IDENTITY:-0} != 1 && ${CHECK_PRIOR_SG:-0} != 1 ]]; then
        timeout 10s ./flow sg-budget new
        for test in initial-sg-{dma,pa,va,service,repeat,length,count,last,early,chain,offset,missing,dma-zero,dma-upper,pa-upper,dma-align,pa-align,va-align,va-zero,pa-zero,length-cpu,buffer} {verify,late}-sg-mapping; do
            timeout 10s ./flow "$test" new
        done
        for test in {verify,late-id}-{client,holder,both,vm}; do
            timeout 10s ./flow "$test" new
        done
    fi
    if [[ ${CHECK_PRIOR_IDENTITY:-0} != 1 ]]; then
        for test in {verify,late}-sg-{dma,pa,va,service,repeat,dma-move,pa-move,length,count,last,early,chain,offset,missing}; do
            timeout 10s ./flow "$test" new
        done
    fi
    timeout 10s ./flow old old
    for test in {verify,late-id}-{context,gem,timeline,queue,domain,batch,resource} raw fixture all-bits bad-code read-fail late-program late-descriptor late-write \
            no-fine alias straddle outside wrong-word readonly extra \
            foreign-device same-resv foreign-target late-sg late-resv late-unpin late-object \
            swapped-fence duplicate reset during-read stale-result missing-store low-canary \
            high-canary bad-generation blocked missing-drain; do
        timeout 10s ./flow "$test" new
    done
    exit 0
fi
args=()
if [[ $# == 2 ]]; then
    [[ $2 == --baseline ]]
    args=("$2")
fi
for test in fixture foreign wrong-ctx wrong-handle same-size bad-page prewritten \
        swapped-fence no-observer duplicate reset during-read stale-result missing-store \
        low-canary high-canary bad-generation blocked missing-drain; do
    timeout 10s ./flow "$test" "${args[@]}"
done
