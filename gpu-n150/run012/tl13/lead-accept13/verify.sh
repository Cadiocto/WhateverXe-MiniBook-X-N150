#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$(dirname "$(realpath "$0")")"
sha256sum --quiet -c SHA256SUMS.txt
echo "PASS: $(wc -l < SHA256SUMS.txt) lead review files. Integrity only."
