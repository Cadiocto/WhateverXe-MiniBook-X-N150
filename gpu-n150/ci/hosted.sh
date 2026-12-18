#!/usr/bin/bash
# Test the host-target Rust crates separately from illumos kmods.
set -euo pipefail
E=$PWD/evidence
stage=$(python3 -c 'import json; print(json.load(open("gpu-n150/ci/request.json"))["stage"])')
if [[ $stage = R4-R* || $stage = N4-R* ]]; then
    cc --version
    cc -m64 -std=c11 -Wall -Wextra -Werror -O1 -fno-omit-frame-pointer -fsanitize=address,undefined \
       -fno-sanitize-recover=all -no-pie gpu-n150/run004/{candidate,test_candidate}.c -o "$RUNNER_TEMP/model"
    rc=0
    ASAN_OPTIONS=detect_leaks=1 "$RUNNER_TEMP/model" || rc=$?
    printf 'offline-sanitizers\t%s\n' "$rc" >> "$E/hosted.tsv"
    if (( rc )); then exit "$rc"; fi
fi
export CARGO_HOME="$RUNNER_TEMP/gpu-host-cargo" CARGO_TARGET_DIR="$RUNNER_TEMP/gpu-host-tests"
mkdir -p "$CARGO_HOME"
sed "s|directory = \"../vendor\"|directory = \"$PWD/inputs/vendor\"|" inputs/cargo-config > "$CARGO_HOME/config.toml"
grep -F "$PWD/inputs/vendor" "$CARGO_HOME/config.toml"
rustup toolchain install 1.97.1 --profile minimal --no-self-update
rustc +1.97.1 -Vv
cargo +1.97.1 -Vv
export CARGO_NET_OFFLINE=true
cd inputs/drm
result=0
run() {
    local name=$1 code=0
    shift
    cargo +1.97.1 test --locked --offline "$@" || code=$?
    printf '%s\t%s\n' "$name" "$code" >> "$E/hosted.tsv"
    if ((code)); then result=$code; fi
}
run hosted-drm -p drm-core -p drm-uapi -p drm-facade
run hosted-virtio -p virtio_gpu --no-default-features
exit "$result"
