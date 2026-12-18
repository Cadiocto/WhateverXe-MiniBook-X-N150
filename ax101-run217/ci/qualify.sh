#!/usr/bin/env bash
set -Eeuo pipefail
export PYTHONDONTWRITEBYTECODE=1
X=$(cd "$(dirname "$0")/.." && pwd)
Y=$X
X=$(realpath "$5")
INPUT=$(realpath "$1")
TOOLS=$(realpath "$2")
BASE=$(realpath "$3")
HEADERS=$(realpath "$4")
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
SRC="$TMP/replay"
cp -a "$INPUT/solnix-1cee7021091f3df92b7816ece2902ff59b37f1be" "$SRC"
IWX="$SRC/src/ports/wifi/iwx"
python3 "$TOOLS/ci/apply-run87-illumos-adaptation.py" --source-root "$SRC"
python3 "$TOOLS/ci/apply-run106-rx-ownership-fix.py" --source-root "$SRC"
python3 "$TOOLS/ci/apply-run106-scan-fix.py" --source-root "$SRC" --wait-header "$TOOLS/patches/iwx_scan_wait.h"
(cd "$IWX"; bash gen-illumos-src.sh --update; bash gen-illumos-src.sh)
cmp "$IWX/build/if_iwx_illumos.c" "$BASE/evidence/run106-generated-iwx-source.c"
# Solaris and GNU diff split adjacent hunks differently. Apply the original separately.
(cd "$IWX"; patch --silent -o "$TMP/canonical.c" upstream/if_iwx.c < "$BASE/evidence/run106-canonical-if_iwx.illumos.patch")
cmp "$TMP/canonical.c" "$IWX/build/if_iwx_illumos.c"
python3 "$X/tests/kernel.py" "$SRC"
python3 "$X/driver/apply.py" "$SRC"
python3 "$Y/driver/apply.py" "$SRC"
ASAN_OPTIONS=detect_leaks=0 python3 "$Y/tests/scan217.py" "$SRC"
python3 -B "$Y/tests/test_tl14_scan_slot.py" "$IWX/build/if_iwx_illumos.c"
python3 -B "$Y/tests/tl14.py" "$SRC"
python3 -B "$Y/tests/rc2_radio.py" "$SRC"
python3 -B "$Y/tests/tl23_radio.py" "$SRC"
python3 -B "$Y/tests/rc4_sta.py" "$SRC"
python3 -B "$Y/tests/rc3_join.py" "$SRC"
ASAN_OPTIONS=detect_leaks=0 python3 "$Y/tests/tx217.py" "$SRC"
python3 "$X/tests/tl_firmware_parser.py" "$IWX/build/if_iwx_illumos.c" "$BASE/payload/iwx-so-a0-hr-b0-77"
ASAN_OPTIONS=detect_leaks=0:quarantine_size_mb=16 UBSAN_OPTIONS=halt_on_error=1 python3 "$X/tests/firmware.py" "$SRC" "$BASE/payload/iwx-so-a0-hr-b0-77"
sed '/^#define ax216_control/i #define ax217_request(a,b) (0)' "$X/tests/kernel.py" > "$TMP/kernel217.py"
SAN=1 ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1 python3 "$TMP/kernel217.py" "$SRC"
ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1 python3 "$Y/tests/rc2_teardown.py" "$X/tests/teardown.py" "$SRC"
ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1 python3 "$X/tests/detach.py" "$SRC"
python3 "$TOOLS/tests/run106-scan-contract.py" --source-root "$SRC" --model "$TOOLS/tests/run106-scan-wait-model.c"
python3 "$TOOLS/tests/rx-ownership-production-contract.py" --source-root "$SRC" --cc gcc --canonical-patch "$IWX/patches/if_iwx.illumos.patch"
cp -r "$INPUT/wifi-ax101/compat/"{sys,net} "$IWX/../iwm/compat-illumos/"
cd "$IWX"
K="$HEADERS"
# OI GCC 14 uses GNU17. C23 changes the meaning of nodev() and nulldev().
gcc --version | head -1
make -f Makefile.illumos CC='gcc -std=gnu17 -fno-pie -c -D__amd64 -D__amd64__ -D__x86_64 -D__EXTENSIONS__' SYSINC="-I$K/uts/intel -I$K/uts/i86pc -I$K/uts/common -I$K/uts/common/sys -I$K/head -I$K/common -I$K/uts/intel/amd64 -I$K/uts/sun -I$(gcc -print-file-name=include)" obj/iwx_glue.o obj/if_iwx.o obj/iwx_gld.o | tee "$TMP/production-commands.log"
python3 "$Y/tests/umac217.py" "$TMP/production-commands.log"
echo "RUN217_QUALIFICATION=PASS"
python3 -B "$Y/tests/fw217.py" "$BASE/payload/iwx-so-a0-hr-b0-77"
python3 -B "$Y/tests/test217.py"
python3 -B "$Y/tests/test_resume.py"
python3 -B "$Y/tests/test_rc2.py"
python3 -B "$Y/tests/test_tl22.py"
python3 -B "$Y/tests/test_stability.py"
python3 -B "$Y/tests/test_tl31.py"
python3 -B "$Y/tests/test_rc4.py"
python3 -B "$Y/tests/profile-check.py" "$Y"
echo TL31_APPS=PASS
python3 -B "$Y/tests/repro_scan_after_dhcp.py" "$Y"
python3 -B "$Y/tests/tls217.py"
bash "$Y/tests/regress.sh" "$X"
python3 -B "$Y/tests/test_manager.py"
python3 -B "$Y/tests/tl12_manual_failure.py" "$Y"
python3 -B "$Y/tests/test_tl12_recovery.py"
echo RUN217_APPS=PASS
