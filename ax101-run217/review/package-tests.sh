#!/bin/bash
# Non-root synthetic tests with actual RC3, TL13 and RUN217 app payloads.
set -euo pipefail
test "$(id -u)" != 0
export PYTHONDONTWRITEBYTECODE=1
X=$(realpath "$1")
base=$(realpath "$2")
rc3=$(realpath "$3")
tl=$(realpath "$4")
release=$(realpath "$5")
pkg="$release/AX101-RUN217-Installer"
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
cp -R "$X/tests" "$t/tests"
cp -R "$rc3/app" "$t/app"
cp -R "$tl/app/." "$t/app/"
cp -R "$pkg/app/." "$t/app/"
diff -qr --exclude=__pycache__ "$X/app" "$t/app"
echo REAL_PAYLOAD_OVERLAY=PASS
bash "$t/tests/regress.sh" "$base"
python3 -B "$t/tests/test_manager.py"
python3 -B "$t/tests/tl12_manual_failure.py" "$t"
python3 -B "$t/tests/test_tl12_recovery.py"
python3 -B "$t/tests/tl13-platform.py" "$pkg"
python3 -B "$t/tests/launch217.py" "$release"
echo LEGACY_PYTHON_183=PASS
python3 -B "$t/tests/test217.py"
python3 -B "$t/tests/test_resume.py"
echo RUN217_PYTHON_46=PASS
python3 -B "$t/tests/test_rc2.py"
echo RC2_APPS=PASS
python3 -B "$t/tests/test_tl22.py"
python3 -B "$t/tests/repro_scan_after_dhcp.py" "$t"
echo TL22_APPS=PASS
python3 -B "$t/tests/test_stability.py"
python3 -B "$t/tests/test_tl31.py"
python3 -B "$t/tests/test_rc4.py"
python3 -B "$t/tests/profile-check.py" "$t"
echo TL31_APPS=PASS
echo RC3_APPS=PASS
python3 -B "$t/tests/test_tl12_desktop.py" "$tl"
echo DESKTOP_PARENT_CONFLICTS=PASS
