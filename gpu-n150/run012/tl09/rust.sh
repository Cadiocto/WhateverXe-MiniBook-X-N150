#!/bin/bash
# Linux-only Rust builds. Private Cargo directory, no access to the network.
set -eu
root=$(realpath "$1")
dev=$(realpath "$2")
input=$(realpath "$3")
out=$(realpath -m "$4")
v=$(dirname "$(realpath "$0")")
mkdir "$out"
printf '%s  %s\n' "$(cat "$v/cargo.sha256")" "$input" | sha256sum -c -
export CARGO_HOME="$out/home" CARGO_NET_OFFLINE=true CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=0 RUSTFLAGS=-Cpanic=abort
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 GIT_ALLOW_PROTOCOL=file
rustc -Vv; cargo -V
test "$(rustc --version)" = 'rustc 1.97.0-nightly (e8e4541ff 2026-04-15)'
mkdir -p "$CARGO_HOME/git/db"
tar -C "$CARGO_HOME" -xzf "$input"
ddibase=$CARGO_HOME/git/db/illumos-ddi-55b5b487ff628d3a
git clone --bare -q "$CARGO_HOME/sysmem/ddi.bundle" "$ddibase"
git --git-dir="$ddibase" symbolic-ref HEAD refs/heads/tl02-pinned
test "$(git --git-dir="$ddibase" rev-parse HEAD)" = e82e75d406275cb4a0bf5c23e294d87c37a9a96c
for m in A0 A1; do
  cd "$dev/$m"
  export CARGO_TARGET_DIR="$out/$m"
  cargo build --frozen --target x86_64-unknown-linux-gnu -p drm-module
  sha256sum "$CARGO_TARGET_DIR/x86_64-unknown-linux-gnu/debug/libdrm_module.a"
  nm -u "$CARGO_TARGET_DIR/x86_64-unknown-linux-gnu/debug/libdrm_module.a" >"$out/$m.stock" 2>"$out/$m.stock.diag"
  if grep 'i_ddi_npe_' "$out/$m.stock"; then exit 1;fi
  export CARGO_TARGET_DIR="$out/$m-private"
  cargo build --frozen --target x86_64-unknown-linux-gnu -p drm-module --features npe-revoke
  private=$CARGO_TARGET_DIR/x86_64-unknown-linux-gnu/debug/libdrm_module.a
  sha256sum "$private"
  nm -u "$private" >"$out/$m.private" 2>"$out/$m.private.diag"
  for f in i_ddi_npe_map_as_v1 i_ddi_npe_unload_v1;do
    grep " U $f$" "$out/$m.private"
  done
  cmp Cargo.lock "$root/inputs/pair/$m/Cargo.lock"
  cmp .cargo/config.toml "$root/inputs/pair/$m/.cargo/config.toml"
done
