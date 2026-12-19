#!/bin/bash
# Keep the original suite and its own parallel jobs. Queue concurrent full
# suites belonging to the same user on the same isolated Linux test host.
set -euo pipefail
export PATH=/usr/bin:/bin LC_ALL=C.UTF-8
test "$(id -u)" != 0 && test "$(uname -s)" = Linux || exit 2
kit=$(realpath "${1:?kit}")
out=$(realpath -m "${2:?new output directory}")
lock="/tmp/ax101-tl70-replay-$UID"
if ! mkdir -m 700 "$lock" 2>/dev/null; then
    test -d "$lock" && test ! -L "$lock" && test -O "$lock" || exit 2
fi
cd "$kit"
exec flock -x --close "$lock" bash repeat-all.sh "$out"
