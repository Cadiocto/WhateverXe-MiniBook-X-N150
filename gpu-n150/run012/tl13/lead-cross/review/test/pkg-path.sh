#!/usr/bin/env bash
# Synthetic cross-prefix test with no installations and no network access.
set -euo pipefail
p=$(mktemp -d)
trap 'rm -rf "$p"' EXIT
mkdir -p "$p/develop/lib/pkgconfig" "$p/lib/pkgconfig"
cat > "$p/develop/lib/pkgconfig/libdrm.pc" <<PC
prefix=$p
Name: libdrm
Description: host path fixture
Version: 2.4.134
PC
export PKG_CONFIG_PATH= PKG_CONFIG_LIBDIR="$p/lib/pkgconfig"
if pkg-config --exists libdrm; then exit 1; fi
echo 'lib/pkgconfig alone: libdrm absent'
export PKG_CONFIG_LIBDIR="$p/develop/lib/pkgconfig"
test "$(pkg-config --modversion libdrm)" = 2.4.134
test "$(pkg-config --variable=prefix libdrm)" = "$p"
echo 'develop/lib/pkgconfig: expected version and prefix. Synthetic path check only.'
