#!/usr/bin/bash
# Test the host-target Rust crates separately from illumos kmods.
set -euo pipefail
E=$PWD/evidence
stage=$(python3 -c 'import json; print(json.load(open("gpu-n150/ci/request.json"))["stage"])')
if [[ $stage = R12-REPLAY ]]; then
    printf 'replay-hosted\t0\n' >> evidence/hosted.tsv
    echo "R12-REPLAY: all regression suites ran in the disposable guest; no hosted Rust or component build."
    exit 0
fi
if [[ $stage = R11-N0[12] || $stage = R10-X0[123] || $stage = R9-U0[12345] || $stage = R8-S0[123456789] || $stage = R8-S10 ]]; then
    rc=0
    python3 -B gpu-n150/ci/test_ci.py -v || rc=$?
    python3 -B -m unittest discover -s gpu-n150/run007 -p test_port.py -v || rc=$?
    python3 -B -m unittest discover -s gpu-n150/run008 -p test_port8.py -v || rc=$?
    if [[ $stage = R11-N0[12] || $stage = R10-X0[123] || $stage = R9-U0[12345] ]]; then
        python3 -B -m unittest discover -s gpu-n150/run009 -p 'test_ci9.py' -v || rc=$?
        if [[ $stage = R11-N0[12] || $stage = R10-X0[123] || $stage > R9-U04 ]]; then
            python3 -B -m unittest discover -s gpu-n150/run009 -p 'test_xkm9.py' -v || rc=$?
        fi
        if [[ $stage = R11-N0[12] || $stage = R10-X0[123] || $stage > R9-U03 ]]; then
            python3 -B -m unittest discover -s gpu-n150/run009 -p 'test_fini9.py' -v || rc=$?
            python3 -B -m unittest discover -s gpu-n150/run009 -p 'test_resolve9.py' -v || rc=$?
        fi
        if [[ $stage = R11-N0[12] || $stage = R10-X0[123] || $stage > R9-U02 ]]; then
            python3 -B -m unittest discover -s gpu-n150/run009 -p 'test_launcher9.py' -v || rc=$?
        fi
        if [[ $stage != R9-U01 ]]; then
            python3 -B -m unittest discover -s gpu-n150/run009 -p 'test_cap9.py' -v || rc=$?
            python3 -B -m unittest discover -s gpu-n150/run009 -p 'test_identity9.py' -v || rc=$?
        fi
    fi
    if [[ $stage = R11-N0[12] || $stage = R10-X0[123] ]]; then
        python3 -B -m unittest discover -s gpu-n150/run010 -v || rc=$?
    fi
    if [[ $stage = R11-N0[12] || $stage = R10-X0[23] ]]; then
        ASAN_OPTIONS=detect_leaks=1 python3 -B gpu-n150/run009/lfp_checks.py || rc=$?
    fi
    if [[ $stage = R11-N0[12] ]]; then
        python3 -B -m unittest discover -s gpu-n150/run011 -v >"$E/controls11.log" 2>&1 || rc=$?
    fi
    printf 'stack-controls\t%s\n' "$rc" >> "$E/hosted.tsv"
    exit "$rc"
fi
if [[ $stage = R11-P0[123456789] || $stage = R11-P10 || $stage = R11-P11 || $stage = R12-D01 || $stage = R12-J0[12] || $stage = R12-K0[12] ]]; then
    rc=0
    python3 -B gpu-n150/ci/test_ci.py -v || rc=$?
    if [[ $stage = R12-K0[12] ]]; then
        ASAN_OPTIONS=detect_leaks=1 UBSAN_OPTIONS=halt_on_error=1 python3 -B gpu-n150/run012/portable12.py > "$E/host-c12.json" || rc=$?
        cmp gpu-n150/evidence/run012/portable12.json "$E/host-c12.json" || rc=$?
    fi
    if [[ $stage = R11-P03 ]]; then
        ASAN_OPTIONS=detect_leaks=1 UBSAN_OPTIONS=halt_on_error=1 python3 -B gpu-n150/run011/witness11.py host "$E" || rc=$?
    fi
    printf 'inventory-controls\t%s\n' "$rc" >> "$E/hosted.tsv"
    exit "$rc"
fi
if [[ $stage = R7-F0[23] ]]; then
    rc=0
    python3 -B -m unittest discover -s gpu-n150/run007 -p test_port.py -v || rc=$?
    printf 'userland-port-tests\t%s\n' "$rc" >> "$E/hosted.tsv"
    exit "$rc"
fi
if [[ $stage = R4-R* || $stage = R[567]-R* || $stage = R10-K0[12] || $stage = N4-R* ]]; then
    cc --version
    cc -m64 -std=c11 -Wall -Wextra -Werror -O1 -fno-omit-frame-pointer -fsanitize=address,undefined \
       -fno-sanitize-recover=all -no-pie gpu-n150/run004/{candidate,test_candidate}.c -o "$RUNNER_TEMP/model"
    rc=0
    ASAN_OPTIONS=detect_leaks=1 "$RUNNER_TEMP/model" || rc=$?
    printf 'offline-sanitizers\t%s\n' "$rc" >> "$E/hosted.tsv"
    if (( rc )); then exit "$rc"; fi
fi
if [[ $stage = R[567]-R* || $stage = R10-K0[12] ]]; then
    rc=0
    ASAN_OPTIONS=detect_leaks=1 python3 -Bu gpu-n150/run005/isolate.py inputs/drm --sanitize || rc=$?
    printf 'trace-sanitizers\t%s\n' "$rc" >> "$E/hosted.tsv"
    if (( rc )); then exit "$rc"; fi
fi
if [[ $stage = R[67]-R* || $stage = R10-K0[12] ]]; then
    for item in typed-sanitizers lifetime-sanitizers; do
        rc=0
        args=(gpu-n150/run006/qualify.py inputs/drm)
        if [[ $item = lifetime-sanitizers ]]; then args=(gpu-n150/run006/lifetime.py); fi
        ASAN_OPTIONS=detect_leaks=1 python3 -Bu "${args[@]}" --sanitize || rc=$?
        printf '%s\t%s\n' "$item" "$rc" >> "$E/hosted.tsv"
        if (( rc )); then exit "$rc"; fi
    done
fi
export CARGO_HOME="$RUNNER_TEMP/gpu-host-cargo" CARGO_TARGET_DIR="$RUNNER_TEMP/gpu-host-tests"
mkdir -p "$CARGO_HOME"
sed "s|directory = \"../vendor\"|directory = \"$PWD/inputs/vendor\"|" inputs/cargo-config > "$CARGO_HOME/config.toml"
grep -F "$PWD/inputs/vendor" "$CARGO_HOME/config.toml"
rustup toolchain install 1.97.1 --profile minimal --no-self-update
rustc +1.97.1 -Vv
cargo +1.97.1 -Vv
export CARGO_NET_OFFLINE=true
result=0
if [[ $stage = R4-R* || $stage = R[567]-R* || $stage = R10-K0[12] || $stage = N4-R* ]]; then
    # Keep the original eight readers and all 50 rounds. Avoid background
    # contention from independent libtest cases. The temporary copy is separate.
    rc=0
    python3 -B gpu-n150/run004/published.py inputs/drm --rust > "$E/drain.log" 2>&1 || rc=$?
    printf 'drain-model\t%s\n' "$rc" >> "$E/hosted.tsv"
    if (( rc )); then result=$rc; fi
    export RUST_TEST_THREADS=1
fi
if [[ $stage = R10-K0[12] ]]; then
    rc=0
    python3 -B gpu-n150/run010/dispatch10.py inputs/drm/usr/src/uts/common/io/drm rustc +1.97.1 > "$E/dispatch10.log" || rc=$?
    cmp "$E/dispatch10.log" gpu-n150/evidence/run010/dispatch.log || rc=$?
    python3 -B -m unittest discover -s gpu-n150/run010 -p test_tables10.py -v || rc=$?
    printf 'dispatch-controls\t%s\n' "$rc" >> "$E/hosted.tsv"
    if (( rc )); then result=$rc; fi
fi
cd inputs/drm
run() {
    local name=$1 code=0
    shift
    timeout --kill-after=15s 25m cargo +1.97.1 test --locked --offline "$@" || code=$?
    printf '%s\t%s\n' "$name" "$code" >> "$E/hosted.tsv"
    if ((code)); then result=$code; fi
}
run hosted-drm -p drm-core -p drm-uapi -p drm-facade
run hosted-virtio -p virtio_gpu --no-default-features
exit "$result"
