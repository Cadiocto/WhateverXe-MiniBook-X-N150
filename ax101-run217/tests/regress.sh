#!/bin/bash
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
X=$(cd "$(dirname "$0")/.." && pwd)
B=$(cd "$1" && pwd)
D=$(mktemp -d)
trap 'rm -rf "$D"' EXIT
cp -R "$B/tests" "$B/install" "$X/app" "$D/"
cd "$D"
for f in test_app.py tl_review_tests.py test_rc2.py tl_late_connection.py test_rc3.py;do
 case "$f" in
 tl*) python3 -B "tests/$f" "$D";;
 *) python3 -B "tests/$f";;
 esac
done
