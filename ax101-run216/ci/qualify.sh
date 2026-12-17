#!/usr/bin/env bash
set -Eeuo pipefail
export PYTHONDONTWRITEBYTECODE=1
X=$(cd "$(dirname "$0")/.." && pwd)
INPUT=$(realpath "$1")
TOOLS=$(realpath "$2")
BASE=$(realpath "$3")
HEADERS=$(realpath "$4")
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
SRC="$TMP/replay"
cp -a "$INPUT/solnix-1cee7021091f3df92b7816ece2902ff59b37f1be" "$SRC"
IWX="$SRC/src/ports/wifi/iwx"
for f in "$X/app/"{monitor,tray,ax101-wifi-priv,ax101-report}; do sh -n "$f"; done
python3 - "$X" "$HEADERS" <<'PY'
import ast,sys
from pathlib import Path
from lxml import etree
x=Path(sys.argv[1])
for f in x.rglob('*.py'):
    source=f.read_text()
    ast.parse(source,feature_version=(3,9))
    compile(source,str(f),'exec')
d=etree.DTD(str(Path(sys.argv[2])/'cmd/svc/dtd/service_bundle.dtd.1'))
d.assertValid(etree.parse(str(x/'app/ax101.xml')))
print('MANIFEST_DTD=PASS PY39_SYNTAX=PASS')
PY
python3 "$X/tests/test_app.py"
python3 "$X/tests/tl_review_tests.py" "$X"
python3 "$X/tests/test_rc2.py"
(cd "$X" && sha256sum -c <<'CHECK'
034588e302d9aafeede5cc554459e79c55f95cfacca1e4156c18988159c77fce  tests/tl_late_connection.py
d45afa153a5b4b00a8c802fee93fa1b438c47b7580eb6d88f100eae6bf84c0d5  driver/run216.patch
CHECK
)
python3 "$X/tests/tl_late_connection.py" "$X"
python3 "$X/tests/test_rc3.py"
python3 "$X/tests/install.py" "$BASE"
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
python3 "$X/tests/tl_firmware_parser.py" "$IWX/build/if_iwx_illumos.c" "$BASE/payload/iwx-so-a0-hr-b0-77"
ASAN_OPTIONS=detect_leaks=0:quarantine_size_mb=16 UBSAN_OPTIONS=halt_on_error=1 python3 "$X/tests/firmware.py" "$SRC" "$BASE/payload/iwx-so-a0-hr-b0-77"
SAN=1 ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1 python3 "$X/tests/kernel.py" "$SRC"
ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1 python3 "$X/tests/teardown.py" "$SRC"
ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1 python3 "$X/tests/detach.py" "$SRC"
python3 "$TOOLS/tests/run106-scan-contract.py" --source-root "$SRC" --model "$TOOLS/tests/run106-scan-wait-model.c"
python3 "$TOOLS/tests/rx-ownership-production-contract.py" --source-root "$SRC" --cc gcc --canonical-patch "$IWX/patches/if_iwx.illumos.patch"
cp -r "$INPUT/wifi-ax101/compat/"{sys,net} "$IWX/../iwm/compat-illumos/"
cd "$IWX"
K="$HEADERS"
# OI GCC 14 uses GNU17. C23 changes the meaning of nodev() and nulldev().
gcc --version | head -1
make -f Makefile.illumos CC='gcc -std=gnu17 -fno-pie -fsyntax-only -D__amd64 -D__amd64__ -D__x86_64 -D__EXTENSIONS__' SYSINC="-I$K/uts/intel -I$K/uts/i86pc -I$K/uts/common -I$K/uts/common/sys -I$K/head -I$K/common -I$K/uts/intel/amd64 -I$K/uts/sun -I$(gcc -print-file-name=include)" obj/iwx_glue.o obj/if_iwx.o obj/iwx_gld.o
echo "HOST_QUALIFICATION=PASS"
