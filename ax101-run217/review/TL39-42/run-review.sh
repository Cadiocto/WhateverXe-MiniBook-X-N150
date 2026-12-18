#!/usr/bin/env bash
# Usage: bash run-review.sh /path/to/ax101-run217
set -eu
here=$(cd "$(dirname "$0")" && pwd)
src=$(cd "${1:?supply the path to ax101-run217}" && pwd)
test -f "$src/app/manager.py" && test -f "$src/tests/test_rc4.py" || exit 2
if [ "$(id -u)" = 0 ]; then echo "Use a non-root test account."; exit 2; fi
unset PYTHONPATH PYTHONOPTIMIZE
py=${PYTHON_FOR_GTK:-/usr/bin/python3}
"$py" -B -c "import gi; gi.require_version('Gtk','3.0'); from gi.repository import Gtk"
rc=0
for suite in test_tl39 test_tl40; do
    "$py" -B "$here/tests/$suite.py" "$src" -v || rc=1
done
exit "$rc"
