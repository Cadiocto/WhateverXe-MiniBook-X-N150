#!/usr/bin/bash
# SPDX-License-Identifier: MIT
# Build the isolated qualification client only. No driver loading or GPU.
set -euo pipefail
export LC_ALL=C PATH=/usr/gcc/14/bin:/usr/bin:/usr/sbin:/usr/gnu/bin
test "$(uname -s)" = SunOS
test "$(isainfo -k)" = amd64
work=$(mktemp -d /var/tmp/tl13-client.XXXXXXXX)
trap 'rm -rf "$work"' EXIT
cp -R "$GITHUB_WORKSPACE/client-src" "$work/"
/usr/bin/bash "$work/client-src/build.sh" "$GITHUB_WORKSPACE/evidence/client" \
    "$GITHUB_WORKSPACE/client-src.sha256"
