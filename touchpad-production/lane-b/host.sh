#!/bin/bash
# Host gates only. Run after the legacy P31 host preflight, in a disposable tree.
set -euo pipefail
c=$(cd "$(dirname "$0")" && pwd)
p=$(dirname "$c")
t=$(cd "$1" && pwd)
l=$(cd "$2" && pwd)
log="$l/04-exact-target-replay-0001-0036.patch-application.log"
set -x
case "${3:-extend}" in
 extend)
   for line in HOST_PREFLIGHT=PASS PATCH_SERIES_COUNT=31 FAILED_COMMANDS=0 TEST_COMMANDS=39; do
     grep -Fxq "$line" "$l/preflight-summary.txt"
   done
   python3 "$c/candidate.py" extend "$t" "$log";;
 check) ;;
 *) exit 2;;
esac
python3 "$c/candidate.py" verify "$t" "$log"
python3 "$c/logging.py" "$t"
bash "$c/hid.sh" "$t" "$t"
python3 "$c/lifecycle.py" "$t"
python3 -B "$c/diagnostics.py" "$t"
ulimit -c 0
python3 "$c/mutations.py" "$t"
bash "$c/syntax.sh" "$t" "$t"/usr/src/uts/intel/tp_iichid/*.c "$t"/usr/src/uts/intel/intel_lpss_i2c/intel_lpss_i2c.c
for name in test-host-c-harnesses test-mapfile-export test-provider-v2 test-lpss-recovery-request-id test-negative-controls; do
 python3 "$p/tests/$name.py" "$t"
done
python3 "$p/tests/test-lpss-locking.py" --source "$t/usr/src/uts/intel/intel_lpss_i2c/intel_lpss_i2c.c"
python3 "$p/tests/test-dw-i2c-executor.py" --kernel-root "$t"
for r in "$l"/build67-runtime-tests/tests/test-p*.py; do
 python3 "$r" --kernel-root "$t" --production-root "$l/build67-runtime-tests"
done
python3 -B "$c/render.py" "$l/lane-b"
python3 "$l/lane-b/compat.py" "$t" "$l/lane-b/usr/src/uts/intel/tp_iichid" "$l/lane-b-compatibility.txt"
python3 "$c/contracts.py" "$t" "$l"
echo LANE_B_HOST_CHECKS=PASS
