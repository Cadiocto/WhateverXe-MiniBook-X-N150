#!/bin/bash
# Build the pinned TL72 kit from a published source SHA and the two SHA-pinned ZIPs.
set -euo pipefail
export PATH=/usr/bin:/bin LC_ALL=C.UTF-8 PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE PYTHONPATH
test "$(id -u)" != 0 && test "$(uname -s)" = Linux || exit 2
tools=$(cd "$(dirname "$0")" && pwd)
R=$(cd "${1:?repository with history}" && pwd)
inputs=$(realpath "${2:?directory containing the two input ZIPs}")
ref=${3:?published full source commit SHA}
work=$(realpath -m "${4:?new workspace}")
mkdir -m 700 "$work"
cd "$work"
k="$work/kit"
V="$work/old"
test "$(git -C "$R" rev-parse "$ref^{commit}")" = "$ref"
git -C "$R" merge-base --is-ancestor ec1feed44f308f6c9a7823d70237da3c93812420 "$ref"
old=AX101-RUN217-RC5-TL70-TEAMLEAD-HANDOFF.zip
task=AX101-TL70-HOLD-TL71-TL72.zip
(cd "$inputs"; sha256sum -c - <<CHECK
51af6eea27c790125d4e0eab21c0885e82e2ecf3762ca6e9322c29f81134e846  $old
15ae260d6ca9d0d4f3c6972794561b464cdb64ed13164c4b765616eb573f19f2  $task
CHECK
)
unzip -q "$inputs/$old" -d "$V"
unzip -q "$inputs/$task" -d task
(cd task && sha256sum --quiet -c SHA256SUMS)
(cd "$V" && sha256sum --quiet -c SHA256SUMS && python3 -IB verify-rc5.py)
unzip -q "$V/Logs.zip" 'native/*' 'ci/*' -d evidence
(cd evidence/native; sha256sum --quiet -c SHA256SUMS; echo '0e1b2377b6f879d9b167319c8378ce6592ece95c999a1285cc2b88946be11c79  iwx'|sha256sum -c -)
mkdir "$k"
cp -a "$V"/{ACTIONS.json,Recovery,TL*-review,*.diff,illumos-*,*REVIEW-HOLD.zip,*TL57-AGENT.zip,*TL64-AGENT-RU.zip,*TL65-TL66.zip,*TL67-TL70.zip,Controls} "$k/"
cd "$R"
set -- RUN217-STATE.md ax101-run217 ax101-run216 ax101-tray-143 .github/workflows/ax101-run217.yml wifi-ax101 run106-support r5-integration-transfer
for pair in TL72=cc13df1007f31d425aea7368da446535dcb74d73 RC5=94714c14b972bb1901586081c67cc394b805a0be TL72-versus-parent=bb4d5345aa027d2e3df2e86754df5f09aec0dbbe;do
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
python3 -IB "$tools/pack-handoff.py" evidence "$k/Logs.zip"
unzip -q "$V/AX101-TL66-FULL-REVIEW-TL67-TL70.zip" -d previous
mkdir "$k/Recovery/TL70"
cp "$V"/{AX101-RUN217-RC5-TL70-Installer.zip,ROLLBACK.txt,BUILD.txt} "$k/Recovery/TL70/"
cp "$inputs/$task" "$k/"
cp "$X"/review/{matrix.py,methods.py,extra-rc5.sh,verify-rc5.py,check-abi.py,guard-rc5.sh,loopback-only.py,paired-rc5.sh,compare-rc5.py,validate-rc5.py,replay-rc5.sh,replay-tl52.sh,replay-tl55.sh,replay-tl57.sh,replay-tl60.sh,replay-tl62.sh,replay-tl64.sh,replay-tl66.sh,replay-tl70.sh,replay-tl72.sh,repeat-all.sh,gui-tests.sh,package-tests.sh,process-tl52.py} "$k/"
cp -a "$X/review/Controls/." "$k/Controls/"
cp "$X"/update/UPDATE-RU.md src/RUN217-STATE.md "$k/"
cp "$X"/driver/run217.patch "$k/driver.patch"
python3 -B "$X/package.py" "$k" "$ref" "$work/evidence/native/iwx" e0ea34923388e30d878f81ea5b9d85fd8ee96e3c 50342435105
cd "$k"
mv AX101-RUN217-Installer.zip AX101-RUN217-RC5-TL72-Installer.zip
mv INSTALL-RUN217.txt INSTALL.txt
echo '/usr/bin/python3 -IB -X utf8 /root/AX101-RUN217-RC5-TL72-Installer/pkg/update.py rollback admin' >ROLLBACK.txt
unzip -p *TL72-Installer.zip AX101-RUN217-Installer/BUILD.txt >BUILD.txt
python3 -B "$X/review/Controls/rc5-package.py"
bash "$tools/manifest.sh" .
