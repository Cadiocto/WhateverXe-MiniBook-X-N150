#!/usr/bin/bash
# Test the host-target Rust crates separately from illumos kmods.
set -euo pipefail
E=$PWD/evidence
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
