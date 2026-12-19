#!/bin/bash
# Build the pinned TL66 kit from Git, the two original ZIPs, and six illumos files.
set -euo pipefail
export PATH=/usr/bin:/bin LC_ALL=C.UTF-8 PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE PYTHONPATH
test "$(id -u)" != 0 && test "$(uname -s)" = Linux || exit 2
tools=$(cd "$(dirname "$0")" && pwd)
R=$(cd "${1:?repository with history}" && pwd)
inputs=$(realpath "${2:?directory containing the two input ZIPs}")
gate=$(realpath "${3:?root containing pinned usr/src/...}")
work=$(realpath -m "${4:?new workspace}")
mkdir -m 700 "$work"
cd "$work"
k="$work/kit"
V="$work/old"
ref=c3e462bb8e320926351c88649270715342a810f4
test "$(git -C "$R" rev-parse "$ref^{tree}")" = df5c493852da5d4c9c7fb030d4b176870cde36f3
old=AX101-RUN217-RC5-TL64-TEAMLEAD-HANDOFF.zip
task=AX101-TL64-HOLD-TL65-TL66.zip
(cd "$inputs"; sha256sum -c - <<CHECK
887ce8a3c3aba35f4d6b40f639e0a90e61350f0c5401b0f7b974e9779521c80e  $old
783df3da77d7fb16a19aeb6bb2535c9a1f70d313d7282ce6e230a72692793388  $task
CHECK
)
unzip -q "$inputs/$old" -d "$V"
unzip -q "$inputs/$task" -d task
(cd task && sha256sum --quiet -c SHA256SUMS)
(cd "$V" && sha256sum --quiet -c SHA256SUMS && python3 -IB verify-rc5.py)
unzip -q "$V/Logs.zip" 'native/*' 'ci/*' -d evidence
(cd evidence/native; sha256sum --quiet -c SHA256SUMS; echo '0e1b2377b6f879d9b167319c8378ce6592ece95c999a1285cc2b88946be11c79  iwx'|sha256sum -c -)
mkdir "$k"
cp -a "$V"/{ACTIONS.json,Recovery,TL*-review,*.diff,illumos-*,*REVIEW-HOLD.zip,*TL57-AGENT.zip,*TL64-AGENT-RU.zip,Controls} "$k/"
cd "$R"
set -- RUN217-STATE.md ax101-run217 ax101-run216 ax101-tray-143 .github/workflows/ax101-run217.yml wifi-ax101 run106-support r5-integration-transfer
for pair in TL66-timing=cfabe6646a3a958506191dec5856a19abc9a8965 TL66-policy=41fc4bee2f0bde4b18c066281e0e4fb6ebf0d834 RC5=94714c14b972bb1901586081c67cc394b805a0be TL66=761a2fc3d5fbb6c49a66145093c7ae3a1a151bd4 TL66-versus-parent=bb4d5345aa027d2e3df2e86754df5f09aec0dbbe;do
    git diff --binary --full-index "${pair#*=}" "$ref" -- RUN217-STATE.md ax101-run217 >"$k/${pair%=*}.diff"
done
git diff --binary --full-index 94714c14b972bb1901586081c67cc394b805a0be "$ref" -- RUN217-STATE.md ax101-run217 | cmp - "$k/RC5.diff"
git log --reverse --format="%H %T %s" 94714c1.."$ref" >"$k/COMMITS.txt"
git archive --format=zip -o "$k/Sources.zip" "$ref" -- "$@"
git ls-tree -r "$ref" -- "$@" >"$k/SOURCE-BLOBS.tsv"
cd "$work"
unzip -q "$k/Sources.zip" -d src
X="$work/src/ax101-run217"
python3 -IB "$X/diagnostics/analysis_test.py"
sed -n '2,7p' "$X/evidence/tl66-illumos.txt" | while read -r sha oid file; do
    echo "$sha  $gate/$file" | sha256sum --quiet -c -
    test "$(git hash-object "$gate/$file")" = "$oid"
    install -Dm644 "$gate/$file" "gate/$file"
done
python3 -IB "$tools/pack-handoff.py" evidence "$k/Logs.zip"
mkdir "$k/Recovery/TL64"
cp "$V"/{AX101-RUN217-RC5-TL64-Installer.zip,ROLLBACK.txt,BUILD.txt} "$k/Recovery/TL64/"
cp "$inputs/$task" "$k/"
python3 -IB "$tools/pack-handoff.py" gate "$k/illumos-tl66.zip"
cp "$X"/review/{matrix.py,methods.py,extra-rc5.sh,verify-rc5.py,check-abi.py,guard-rc5.sh,loopback-only.py,paired-rc5.sh,compare-rc5.py,validate-rc5.py,replay-rc5.sh,replay-tl52.sh,replay-tl55.sh,replay-tl57.sh,replay-tl60.sh,replay-tl62.sh,replay-tl64.sh,replay-tl66.sh,repeat-all.sh,gui-tests.sh,package-tests.sh,process-tl52.py} "$k/"
cp -a "$X/review/Controls/." "$k/Controls/"
cp "$X"/update/UPDATE-RU.md src/RUN217-STATE.md "$k/"
cp "$X"/driver/run217.patch "$k/driver.patch"
python3 -B "$X/package.py" "$k" "$ref" "$work/evidence/native/iwx" e0ea34923388e30d878f81ea5b9d85fd8ee96e3c 50342435105
cd "$k"
mv AX101-RUN217-Installer.zip AX101-RUN217-RC5-TL66-Installer.zip
mv INSTALL-RUN217.txt INSTALL.txt
echo '/usr/bin/python3 -IB -X utf8 /root/AX101-RUN217-RC5-TL66-Installer/pkg/update.py rollback admin' >ROLLBACK.txt
unzip -p *TL66-Installer.zip AX101-RUN217-Installer/BUILD.txt >BUILD.txt
python3 -B "$X/review/Controls/rc5-package.py"
echo 'b502be3acdab08b1d7e5158161906195045cd291dd8c8a2526fd35a7542345ba  AX101-RUN217-RC5-TL66-Installer.zip' | sha256sum -c -
bash "$tools/manifest.sh" .
