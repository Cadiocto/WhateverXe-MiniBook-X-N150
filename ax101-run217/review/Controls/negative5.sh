#!/bin/bash
# Called in replay.sh's disposable work area, Linux non-root only.
set -euo pipefail
[ "$(id -u)" != 0 ] && [ "$(uname -s)" = Linux ] || exit 2
K=$1
export PYTHONDONTWRITEBYTECODE=1 ASAN_OPTIONS=detect_leaks=0
X=$PWD/project/ax101-run217
Q=$PWD/project/ax101-run216
TOOLS=$PWD/project/wifi-ax101
R=$PWD/negative
mkdir "$R"
if [ "${2-}" != tl14 ];then
 old="$R/tl31"
 cp -R base42 "$old"
 (cd "$old";git apply -R --whitespace=nowarn "$K/TL31.diff")
 cmp "$X/tests/profile-check.py" "$K/TL31-review/profile-check.py"
 r=0
 python3 -B "$K/TL31-review/profile-check.py" "$old/ax101-run217" >"$R/repro" || r=$?
 test "$r" = 1
 cmp "$R/repro" "$K/TL31-review/profile-check.log"
 cat "$R/repro"
 python3 -B "$K/TL31-review/profile-check.py" "$X"
 cp "$X/tests/test_tl31.py" "$old/ax101-run217/tests/"
 red=(Migration.test_bad_override Migration.test_corrupt_hidden_record Migration.test_duplicates Migration.test_forget_must_not_roam_back Migration.test_mixed_and_legacy_restart Migration.test_priority_and_no_rewrite Migration.test_prohibited_duplicate Migration.test_rekey_only_one Migration.test_three_addresses_two_bands_and_new_channel Migration.test_policy_change_before_send Migration.test_key_change_before_send)
 if python3 -B "$old/ax101-run217/tests/test_tl31.py" "${red[@]}" >"$R/red31" 2>&1;then exit 1;fi
 grep -Fx 'FAILED (failures=11)' "$R/red31"
 grep '^FAIL: test_' "$R/red31"
 python3 -B "$X/tests/test_tl31.py" "${red[@]}"
 echo TL31_NEGATIVE_PAIR=PASS
fi
# A previous build runs unmodified control logic. Only new fixtures are added.
cp -R base42 "$R/tl14-release"
(cd "$R/tl14-release";git apply -R --whitespace=nowarn "$K/RC2.diff")
cp "$X/tests/test_rc2.py" "$R/tl14-release/ax101-run217/tests/"
for rev in "$R/tl14-release/ax101-run217" "$X";do
 rc=0
 python3 -B "$rev/tests/test_rc2.py" RC2.test_old_ack_tag_on_legacy_refresh RC2.test_pause_no_pin >"$R/rc2-test" 2>&1 || rc=$?
 if [ "$rev" = "$X" ]; then
   test "$rc" = 0
   grep -Fx 'OK' "$R/rc2-test"
 else
   test "$rc" = 1
   grep -E '^FAIL: test_(old_ack_tag_on_legacy_refresh|pause_no_pin)' "$R/rc2-test"
   grep -Fx 'FAILED (failures=2)' "$R/rc2-test"
 fi
done
echo RC2_NEGATIVE_PAIR=PASS
cp -R base42 "$R/rc2"
(cd "$R/rc2";git apply -R --whitespace=nowarn "$K/RC3.diff")
rc2="$R/rc2/ax101-run217"
cp "base42/ax101-run217/tests/test_stability.py" "$rc2/tests/"
red=(Stability.test_on_is_not_loss Stability.test_intentional_switch_is_not_loss
     Stability.test_fast_confirmation Stability.test_no_open_entry Stability.test_profile_after_port_before_lease
     Stability.test_live_tree_not_fresh Stability.test_parked_end)
if python3 -B "$rc2/tests/test_stability.py" "${red[@]}" >"$R/red24" 2>&1;then exit 1;fi
grep -Fx 'FAILED (failures=7)' "$R/red24"
grep '^FAIL: test_' "$R/red24"
python3 -B "$X/tests/test_stability.py" "${red[@]}"
echo RC3_NEGATIVE_PAIR=PASS
if [ "${2:-full}" != tl14 ]; then
unzip -q "$K/Recovery/AX101-RUN216-RC3-Complete-Release.zip" -d "$R"
(cd "$R/AX101-RUN216-RC3-Complete-Release" && bash extra/negative-controls.sh)
unzip -q "$K/Controls/Before-TL12.zip" -d "$R"
T="$R/AX101-WiFi-Tray-1.4.3-Sources"
(cd "$T" && sha256sum --quiet -c SHA256SUMS)
if python3 -B "$X/tests/tl12_manual_failure.py" "$T" >"$R/tx12" 2>&1;then exit 1;fi
grep '^FAIL: test_TL12_enable_auto_after_manual_failure' "$R/tx12"
grep -Fx 'FAILED (failures=1)' "$R/tx12"
cp -R base42 "$R/before"
(cd "$R/before"; git apply -R --whitespace=nowarn "$K/Controls/TL13-update.diff";git apply -R --whitespace=nowarn "$K/resume.diff")
if python3 -B project/ax101-tray-143/tests/tl13-illumos.py "$R/before/ax101-tray-143/update" headers/usr/src/cmd/profiles/profiles.c >"$R/tx13" 2>&1;then exit 1;fi
grep -Fx 'RuntimeError: RBAC' "$R/tx13"
B="$R/before/ax101-run217"
cp "base42/ax101-run217/tests/test_resume.py" "$B/tests/"
if python3 -B "$B/tests/test_resume.py" >"$R/apps" 2>&1; then exit 1;fi
grep -Fx 'FAILED (failures=7, errors=3)' "$R/apps"
grep -E '^(FAIL|ERROR): test_' "$R/apps"
fi
SRC="$R/base"
cp -a r5/solnix-1cee7021091f3df92b7816ece2902ff59b37f1be "$SRC"
python3 "$TOOLS/ci/apply-run87-illumos-adaptation.py" --source-root "$SRC"
python3 "$TOOLS/ci/apply-run106-rx-ownership-fix.py" --source-root "$SRC"
python3 "$TOOLS/ci/apply-run106-scan-fix.py" --source-root "$SRC" --wait-header "$TOOLS/patches/iwx_scan_wait.h"
(cd "$SRC/src/ports/wifi/iwx"; bash gen-illumos-src.sh --update; bash gen-illumos-src.sh)
python3 "$Q/driver/apply.py" "$SRC"
if [ "${2-}" != tl14 ];then
 cp -R base42 "$R/tl31-base"
 (cd "$R/tl31-base";git apply -R --whitespace=nowarn "$K/RC4.diff")
 cp -a "$SRC" "$R/pre4"
 before="$R/tl31-base/ax101-run217"
 python3 "$before/driver/apply.py" "$R/pre4"
 if python3 "$X/tests/rc4_sta.py" "$R/pre4" --baseline >"$R/repro34" 2>&1;then exit 1;fi
 grep -Fx LAST_TXQ_STILL_OWNED "$R/repro34"
 python3 "$K/Controls/rc4-bgqueue.py" "$R/pre4" --baseline
 python3 "base42/ax101-run217/tests/rc4_negative.py" "$before" --baseline
 python3 "$X/tests/rc4_negative.py" "$X"
fi
# Restore precisely the audited a232c8a before the TL14 fix.
cp -R base42 "$R/tl14-old"
(cd "$R/tl14-old"; git apply -R --whitespace=nowarn "$K/TL14.diff")
cp -a "$SRC" "$R/pre14"
python3 "$R/tl14-old/ax101-run217/driver/apply.py" "$R/pre14"
old="$R/pre14/src/ports/wifi/iwx/build/if_iwx_illumos.c"
echo "d4c0c46422e8cee701cefe8dce6b4ea56cd824302a5c7ed817f1f147199ebba7  $old" | sha256sum -c -
cmp "$X/tests/test_tl14_scan_slot.py" "$K/TL14-review/test_tl14_scan_slot.py"
rc=0
python3 -B "$X/tests/test_tl14_scan_slot.py" "$old" >"$R/repro14" || rc=$?
test "$rc" = 1
cmp "$K/TL14-review/TL14-repro.log" "$R/repro14"
cat "$R/repro14"
echo TL14_ORIGINAL_NEGATIVE=PASS
cp -a "$SRC" "$R/post14"
python3 "$X/driver/apply.py" "$R/post14"
ulimit -c 0
python3 -B "$X/tests/rc2_negative.py" "$R/post14"
# Restore precisely 335cd5f. Keep both review scripts byte-identical.
cp -R base42 "$R/hold"
(cd "$R/hold";git apply -R --whitespace=nowarn "$K/TL22-23.diff")
hold="$R/hold/ax101-run217"
for case in repro_scan_after_dhcp.py repro_radio_watchdog.py;do
 cmp "$X/tests/$case" "$K/TL22-TL23-review/$case"
done
if python3 -B "$X/tests/repro_scan_after_dhcp.py" "$hold" >"$R/repro22" 2>&1;then exit 1;fi
grep '^AssertionError: FAIL: no UMAC scan' "$R/repro22"
cp "$X/tests/test_tl22.py" "$hold/tests/"
if python3 -B "$hold/tests/test_tl22.py" ScanLease.test_auto_only ScanLease.test_manual_only >"$R/intent" 2>&1;then exit 1;fi
grep -Fx 'FAILED (failures=2)' "$R/intent"
cp -a "$SRC" "$R/pre23"
python3 "$hold/driver/apply.py" "$R/pre23"
build="$R/pre23/src/ports/wifi/iwx/build"
echo "2915d90424b124b207f6c1d98b5f4671ced16f882dff49c4431b7521cd282a32  $build/if_iwx_illumos.c"|sha256sum -c -
cp "$build/if_iwx_illumos.c" "$R/run106-generated-iwx-source.c"
cp "$build/dev/pci/if_iwxvar.h" "$R/run106-generated-iwxvar.h"
python3 -B "$X/tests/repro_radio_watchdog.py" "$R" >"$R/repro23"
grep 'RC2_WATCHDOG_UNBOUNDED_BRANCHES=REPRODUCED' "$R/repro23"
if python3 -B "$X/tests/tl23_radio.py" "$R/pre23" >"$R/red23" 2>&1;then exit 1;fi
test "$(grep -c 'losses=0 first_ms=0' "$R/red23")" = 2
grep 'SIGABRT' "$R/red23"
python3 -B "$X/tests/rc3_mutations.py" "$R/post14"
python3 -B "$X/tests/tl23_negative.py" "$R/post14"
echo TL22_TL23_NEGATIVE_PAIR=PASS
cp -R base42 "$R/first"
(cd "$R/first";git apply -R --whitespace=nowarn "$K/first.diff")
old="$R/first/ax101-run217"
cp "$X/tests/test_rc2.py" "$old/tests/"
if python3 -B "$old/tests/test_rc2.py" RC2.test_primary_not_inherited RC2.test_epoch_swap_during_late RC2.test_same_prefix_wrong_router RC2.test_consumed_before_stat >"$R/review" 2>&1;then exit 1;fi
grep -Fx 'FAILED (failures=3, errors=1)' "$R/review"
grep -E '^(ERROR|FAIL): test_' "$R/review"
grep -Fx 'PermissionError' "$R/review"
cp -a "$SRC" "$R/old-driver"
python3 "$old/driver/apply.py" "$R/old-driver"
if LC_ALL=C python3 -B "$X/tests/tl14.py" "$R/old-driver" >"$R/drain" 2>&1;then exit 1;fi
grep -F 'aborts==1' "$R/drain"
echo RC2_REVIEW_CONTROLS=PASS
new="$R/post14/src/ports/wifi/iwx/build/if_iwx_illumos.c"
python3 -B "$X/tests/test_tl14_scan_slot.py" "$new" >"$R/fix14"
grep -E '^FOREGROUND_ITERATION: .*new_submit=0 .* PASS$' "$R/fix14"
grep -E '^LEGACY_BG_ABORT: .*new_submit=0 abort_ACKs=1 .* PASS$' "$R/fix14"
echo TL14_FIXED_POSITIVE=PASS
python3 -B "$K/Controls/tl14-stack.py" "$X" "$R/post14"
LC_ALL=C python3 -B "$K/Controls/tl14-mutations.py" "$X" "$R/post14"
if [ "${2:-full}" = tl14 ]; then
    python3 -B "$X/tests/tl14.py" "$R/post14"
    python3 -B "$X/tests/fw217.py" "$PWD/old216/payload/iwx-so-a0-hr-b0-77"
    INPUT=$PWD/r5
    IWX=$R/post14/src/ports/wifi/iwx
    HEADERS=$PWD/headers/usr/src
    TMP=$R
    Y=$X
    cp -r "$INPUT/wifi-ax101/compat/"{sys,net} "$IWX/../iwm/compat-illumos/"
    cd "$IWX"
    K="$HEADERS"
    # OI GCC 14 uses GNU17. C23 changes the meaning of nodev() and nulldev().
    gcc --version | head -1
    make -f Makefile.illumos CC='gcc -std=gnu17 -fno-pie -c -D__amd64 -D__amd64__ -D__x86_64 -D__EXTENSIONS__' SYSINC="-I$K/uts/intel -I$K/uts/i86pc -I$K/uts/common -I$K/uts/common/sys -I$K/head -I$K/common -I$K/uts/intel/amd64 -I$K/uts/sun -I$(gcc -print-file-name=include)" obj/iwx_glue.o obj/if_iwx.o obj/iwx_gld.o | tee "$TMP/production-commands.log"
    python3 "$Y/tests/umac217.py" "$TMP/production-commands.log"
    echo REPLAY_TL14=PASS
    exit 0
fi
python3 "$B/driver/apply.py" "$SRC"
if python3 "$X/tests/tx217.py" "$SRC" >"$R/tx" 2>&1;then exit 1;fi
grep -Fx 'FAIL truncated TX payload=40 need=48 retired=1 timer=0' "$R/tx"
echo NEGATIVE_CONTROLS=PASS
