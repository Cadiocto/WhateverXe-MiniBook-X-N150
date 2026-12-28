#!/usr/bin/env bash
# Verify files offline. This never runs project code.
set -euo pipefail
cd "$(dirname "$(realpath "$0")")"
sha256sum --quiet -c SHA256SUMS.txt
echo "OK: $(wc -l < SHA256SUMS.txt) SHA-256 checks. Read 01-AGENT-RU.md."
