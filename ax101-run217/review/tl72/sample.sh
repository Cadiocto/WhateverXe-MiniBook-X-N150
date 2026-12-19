#!/bin/bash
set -euo pipefail
export PATH=/usr/bin:/bin LC_ALL=C.UTF-8
test "$(id -u)" != 0
tools=$(cd "$(dirname "$0")" && pwd)
x=$(realpath "${1:?extracted ax101-run217}")
o=$(realpath -m "${2:?new sample directory}")
mkdir -m 700 "$o"
cd "$x"
for t in test_rc5 test_rc2 test_rc4 test_manager test217 test_tl31 test_tl50 test_tl53 test_tl57 test_tl55 test_tl52 test_tl51 test_tl53_paths timing66 extra66 boot66 boundaries70 cross70 edges72 analysis_test;do
    args=()
    p="tests/$t.py"
    case "$t" in
      *66|boundaries70|edges72) args=("$x/app");;
      cross70) args=("$x/app" matrix "$o");;
      analysis_test) p=diagnostics/analysis_test.py;;
    esac
    python3 -IB "$tools/observe.py" "$x" "$o/$t.json" "$p" "${args[@]}" >"$o/$t.log" 2>&1 || { tail "$o/$t.log";exit 1; }
    echo "$t PASS"
done
bash "$tools/gui-sample.sh" "$o" "$x"
