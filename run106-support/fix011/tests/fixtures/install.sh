#!/usr/bin/bash
set -Eeuo pipefail
ROOT=$(cd -- "$(dirname -- "$0")" && pwd)
OUT=${1:-/var/tmp/ax101-run153-r4-$(date -u +%Y%m%dT%H%M%SZ)}
mkdir -p "$OUT"
exec > >(tee -a "$OUT/install.log") 2>&1
echo "RUN153_R4_INSTALL_BEGIN=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
"$ROOT/verify-bundle.sh"
"$ROOT/preflight.sh"
"$ROOT/install-manual.sh"
"$ROOT/register-driver.sh"
"$ROOT/load-and-verify-attach.sh" "$OUT/attach"
# Discovery is a separate hard gate; PASS requires real ESSID/BSSID rows.
"$ROOT/physical-ax101-validation.sh" "$OUT/scan"
echo "WPA2_ASSOCIATION=NOT_TESTED"
echo "DHCP_DNS_INTERNET=NOT_TESTED"
echo "AX101_FULL_INSTALL_AND_SCAN=PASS"
echo "EVIDENCE_DIRECTORY=$OUT"
