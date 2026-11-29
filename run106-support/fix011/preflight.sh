#!/usr/bin/bash
set -Eeuo pipefail
ROOT=$(cd -- "$(dirname -- "$0")" && pwd)
TARGET_KERNEL=illumos-c893fd03ad
fail() { echo "PREFLIGHT=NOT_PROVEN: $*" >&2; exit 2; }
[ "$(id -u)" -eq 0 ] || fail "run as root/pfexec"
[ "$(uname -v)" = "$TARGET_KERNEL" ] || fail "kernel mismatch: $(uname -v)"
[ "$(isainfo -k 2>/dev/null || true)" = amd64 ] || fail "expected amd64 kernel"
command -v prtconf >/dev/null 2>&1 || fail "prtconf missing"
command -v dladm >/dev/null 2>&1 || fail "dladm missing"
command -v dtrace >/dev/null 2>&1 || fail "DTrace missing"
command -v devfsadm >/dev/null 2>&1 || fail "devfsadm missing"
command -v python3 >/dev/null 2>&1 || fail "python3 missing for strict PCI identity parser"
TMP=$(mktemp "${TMPDIR:-/tmp}/ax101-prtconf.XXXXXXXX") || fail "cannot create private prtconf capture"
trap 'rm -f "$TMP"' EXIT HUP INT TERM
prtconf -pv > "$TMP" 2>&1 || fail "prtconf -pv failed"
python3 "$ROOT/verify-ax101-prtconf.py" "$TMP" || fail "PCI identity 8086:54F0 / subsystem 8086:0244 / function 00:14.3 not proven in one Node"
echo "KERNEL=$TARGET_KERNEL"
echo "AX101_PCI=8086:54F0"
echo "AX101_SUBSYSTEM=8086:0244"
echo "AX101_FUNCTION=00:14.3"
echo "PREFLIGHT=PASS"
