#!/bin/sh
set -eu
PATCH="$(dirname "$0")/../patches/0001-register-intel-lpss-i2c-driver.patch"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT HUP INT TERM
mkdir -p "$TMP/usr/src/uts/intel"
cat > "$TMP/usr/src/uts/intel/Makefile.intel" <<'EOF'
DRV_KMODS	+= intel_nhm
DRV_KMODS	+= ip
DRV_KMODS	+= ip6
EOF
(
  cd "$TMP"
  git apply --check "$OLDPWD/$PATCH"
  git apply "$OLDPWD/$PATCH"
)
test "$(grep -c '^DRV_KMODS[[:space:]]*+= intel_lpss_i2c$' "$TMP/usr/src/uts/intel/Makefile.intel")" -eq 1
