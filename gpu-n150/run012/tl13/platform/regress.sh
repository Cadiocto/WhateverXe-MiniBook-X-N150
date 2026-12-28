#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
export LC_ALL=C ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
d=$(dirname "$(realpath "$0")")
root=$(realpath "${1:?staged A0 and A1 directory}")
cd "$d/../.."
python3 -IB tl12/owner/admission.py "$root"
for a in A0 A1; do
    echo "$a"
    bash tl13/platform/probe.sh "$root/$a"
    for case in private irq-work halt cancel consumed poststop teardown words; do
        bash "tl11/kernel/$case.sh" "$root/$a"
    done
done
