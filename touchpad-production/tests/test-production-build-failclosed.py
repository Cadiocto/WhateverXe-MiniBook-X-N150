#!/usr/bin/env python3
"""Execute the same fail-closed shell helper used by the OpenIndiana build.

The test drives controlled nightly/package/module/ZIP failures in child Bash
processes, records each command's stdout/stderr/exit, and verifies that none
can reach the production acceptance success marker. The helper is deliberately
POSIX shell syntax and is sourced by the real ksh93 production runner.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import tempfile

HARNESS = r'''#!/usr/bin/env bash
set -eu
. "$1"
mode=$2
work=$3
nightly_rc=$4
production_capture_nightly "$work/nightly-console.log" bash "$work/fake-nightly.sh" "$nightly_rc"
recorded_rc=$PRODUCTION_NIGHTLY_RC
printf 'NIGHTLY_RC_CAPTURED=%s\\n' "$recorded_rc"
case "$mode" in
  nightly_failure)
    # Subsequent simulated module/package/archive gates succeed. The final
    # full-nightly acceptance check must still fail closed.
    production_require_nightly_success "$recorded_rc"
    ;;
  packaging_failure)
    bash "$work/required-packaging-step.sh"
    production_require_nightly_success "$recorded_rc"
    ;;
  module_failure)
    module_failures=0
    if bash "$work/module-verification-step.sh"; then
      echo MODULE_VERIFICATION=PASS
    else
      module_failures=1
      echo MODULE_VERIFICATION=FAIL
    fi
    if [ "$module_failures" -ne 0 ]; then
      echo PRODUCTION_ACCEPTANCE=FAIL_MODULE_VERIFICATION
      exit 1
    fi
    production_require_nightly_success "$recorded_rc"
    ;;
  zip_reextract_failure)
    python3 "$work/zip-reextract-verification.py"
    production_require_nightly_success "$recorded_rc"
    ;;
  success_control)
    bash "$work/required-packaging-step.sh"
    bash "$work/module-verification-step.sh"
    python3 "$work/zip-reextract-verification.py"
    production_require_nightly_success "$recorded_rc"
    ;;
  *)
    echo "unknown mode: $mode" >&2
    exit 64
    ;;
esac
'''


def write_script(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")
    path.chmod(0o755)


def run_case(tmp: Path, helper: Path, mode: str, nightly_rc: int,
             expected_nonzero: bool) -> dict[str, object]:
    work = tmp / mode
    work.mkdir(parents=True, exist_ok=True)
    write_script(work / "fake-nightly.sh", '#!/usr/bin/env bash\nexit "$1"\n')
    write_script(work / "required-packaging-step.sh", "#!/usr/bin/env bash\nexit 31\n")
    write_script(work / "module-verification-step.sh", "#!/usr/bin/env bash\nexit 32\n")
    (work / "zip-reextract-verification.py").write_text(
        "raise SystemExit(33)\n", encoding="utf-8"
    )
    if mode == "success_control":
        write_script(work / "required-packaging-step.sh", "#!/usr/bin/env bash\necho PACKAGE_STEP=PASS\nexit 0\n")
        write_script(work / "module-verification-step.sh", "#!/usr/bin/env bash\necho MODULE_STEP=PASS\nexit 0\n")
        (work / "zip-reextract-verification.py").write_text(
            "print('ZIP_REEXTRACT_VERIFY=PASS')\n", encoding="utf-8"
        )
    result = subprocess.run(
        ["bash", "-e", str(tmp / "harness.sh"), str(helper), mode,
         str(work), str(nightly_rc)],
        text=True, capture_output=True, check=False,
    )
    log = {
        "mode": mode,
        "command": ["bash", "-e", str(tmp / "harness.sh"), str(helper),
                    mode, str(work), str(nightly_rc)],
        "exit_code": result.returncode,
        "stdout": result.stdout,
        "stderr": result.stderr,
        "expected_nonzero": expected_nonzero,
        "pass": (result.returncode != 0) == expected_nonzero,
        "nightly_console": (work / "nightly-console.log").read_text(
            encoding="utf-8", errors="replace"
        ) if (work / "nightly-console.log").exists() else "MISSING",
    }
    return log



def run_live_noise_mirror_case(tmp: Path, helper: Path) -> dict[str, object]:
    work = tmp / "live-noise-mirror"
    work.mkdir(parents=True, exist_ok=True)
    fake_nightly = work / "fake-nightly.sh"
    write_script(fake_nightly, """#!/usr/bin/env bash
set -eu
progress_log="$1"
noise_dir="/tmp/nightly.tmpdir.${BASHPID}"
mkdir -p "$noise_dir"
printf 'NIGHTLY_LOG_FIRST_CHUNK\\n' > "$progress_log"
printf 'BUILD_NOISE_FIRST_CHUNK\\n' > "$noise_dir/build_noise"
sleep 1
printf 'NIGHTLY_LOG_SECOND_CHUNK\\n' >> "$progress_log"
printf 'BUILD_NOISE_SECOND_CHUNK\\n' >> "$noise_dir/build_noise"
sleep 2
""")
    harness = work / "run-live-mirror.sh"
    write_script(harness, """#!/usr/bin/env bash
set -eu
. "$1"
production_capture_nightly_live "$2" "$3" "$4" "$5" "$6" bash "$7" "$5"
printf 'NIGHTLY_RC_CAPTURED=%s\\n' "$PRODUCTION_NIGHTLY_RC"
""")
    console = work / "nightly-console.log"
    noise = work / "nightly-build-noise.log"
    resources = work / "nightly-resource-watch.log"
    progress_source = work / "nightly-source.log"
    progress_target = work / "nightly-live.log"
    result = subprocess.run(
        ["bash", str(harness), str(helper), str(console), str(noise),
         str(resources), str(progress_source), str(progress_target), str(fake_nightly)],
        text=True, capture_output=True, check=False, timeout=30,
    )
    mirrored = noise.read_text(encoding="utf-8", errors="replace") if noise.exists() else ""
    progress = progress_target.read_text(encoding="utf-8", errors="replace") if progress_target.exists() else ""
    status_path = Path(str(noise) + ".status")
    status = status_path.read_text(encoding="utf-8", errors="replace") if status_path.exists() else ""
    source_path = next(
        (line.split("=", 1)[1] for line in status.splitlines()
         if line.startswith("NIGHTLY_BUILD_NOISE_SOURCE=")),
        "",
    )
    if source_path:
        import shutil
        shutil.rmtree(Path(source_path).parent, ignore_errors=True)
    ok = (
        result.returncode == 0
        and "NIGHTLY_RC_CAPTURED=0" in result.stdout
        and "BUILD_NOISE_FIRST_CHUNK" in mirrored
        and "BUILD_NOISE_SECOND_CHUNK" in mirrored
        and "NIGHTLY_BUILD_NOISE_MIRRORED_BYTES=" in status
        and "NIGHTLY_LOG_FIRST_CHUNK" in progress
        and "NIGHTLY_LOG_SECOND_CHUNK" in progress
        and "NIGHTLY_LOG_MIRRORED_BYTES=" in status
    )
    return {
        "mode": "live_noise_and_progress_log_mirror",
        "command": ["bash", str(harness), str(helper), str(console), str(noise),
                    str(resources), str(progress_source), str(progress_target), str(fake_nightly)],
        "exit_code": result.returncode,
        "stdout": result.stdout,
        "stderr": result.stderr,
        "mirrored_noise": mirrored,
        "mirrored_nightly_log": progress,
        "mirror_status": status,
        "pass": ok,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--production-root", type=Path, required=True)
    ap.add_argument("--evidence-dir", type=Path)
    args = ap.parse_args()

    build_dir = args.production_root / "build"
    runner = build_dir / "run-production-build.ksh"
    helper = build_dir / "production-acceptance.ksh"
    if not runner.is_file() or not helper.is_file():
        print("FAIL production runner/helper missing")
        return 2
    source = runner.read_text(encoding="utf-8")
    required_integration = [
        ("production-helper-sourced", '. "$GITHUB_WORKSPACE/touchpad-production/build/production-acceptance.ksh"' in source),
        ("shared-nightly-capture-used", "production_capture_nightly" in source),
        ("live-nightly-noise-mirror-used", "production_capture_nightly_live" in source),
        ("guest-local-source-copy-used", 'LOCAL_BUILD_ROOT="/var/tmp/chuwi-touchpad-${GITHUB_RUN_ID}"' in source and 'tar -xf "$SOURCE_ARCHIVE" -C "$LOCAL_BUILD_ROOT"' in source),
        ("live-nightly-progress-log-mirror-used", '"$TARGET/log/nightly.log"' in source and '"$LOGDIR/nightly-live.log"' in source),
        ("post-nightly-log-source-correct", 'NIGHTLY_LOG="$CODEMGR_WS/log/nightly.log"' in source),
        ("mirrored-nightly-log-fallback", 'cp "$LOGDIR/nightly-live.log" "$LOGDIR/nightly.log"' in source and "NIGHTLY_LOG_MISSING=" in source),
        ("guest-local-partial-module-harvest", "production_harvest_guest_target" in source and "trap 'production_harvest_guest_target' EXIT" in source and '$TARGET/proto/root_i386/kernel/drv/amd64' in source and '$LOGDIR/guest-harvest' in source),
        ("canonical-system-i2c-pkgfmt-enforced", 'grep -Fxq "PKGFMT_CHANGED=NO" "$LOGDIR/pkgfmt-status.txt"' in source),
        ("zip-restores-unix-executable-mode", "stat.S_IMODE(archived_mode)" in source and "os.chmod(extracted, stat.S_IMODE(archived_mode))" in source and 'test -x "$STAGING/verify-package.sh"' in source),
        ("nightly-artifact-paths-normalized", 'normalize-build-logs.py' in source and 'nightly-artifacts-path-map.csv' in source),
        ("package-verifier-pins-current-patch-manifest",
         "e0f9ccd8277df8a1afdf11cc8392e70e9ed8f94e0a3ab6c696d9e7acf6072c9d" in
         (args.production_root / "package/verify-package.sh").read_text(encoding="utf-8") and
         "6a56e86d0b22f11bc698daf853e27ce71a81709bab1553e226e7b5926e0e1502" in
         (args.production_root / "package/verify-package.sh").read_text(encoding="utf-8") and
         "4a51288d3b034e62dafe6e911f1d68a88ecb37dee1b4483f5d61081fbb5395fd" in
         (args.production_root / "package/verify-package.sh").read_text(encoding="utf-8") and
         "314585b66d59cfa57e90b1dab6d8622326e74019379a9aeada9e5ea03eaa4358" in
         (args.production_root / "package/verify-package.sh").read_text(encoding="utf-8") and
         "3e6639c608d9157f9f20474e8aefe465c0cf0cab711b02e716405615510a24da" and
         "fa01dd4c18424c318aac91b655b099fa7817e392608455609c0eef4ad8b23348" in
         (args.production_root / "package/verify-package.sh").read_text(encoding="utf-8") in
         (args.production_root / "package/verify-package.sh").read_text(encoding="utf-8") and
         "8300fbc0912a351907e7355f70ebd5ffd8843ec568851e997374cab38d589bd2" in
         (args.production_root / "package/verify-package.sh").read_text(encoding="utf-8")),
        ("dmake-concurrency-bounded", "export DMAKE_MAX_JOBS=2" in source),
        ("captured-nightly-status-used", "nightly_rc=$PRODUCTION_NIGHTLY_RC" in source),
        ("shared-nightly-acceptance-used", 'production_require_nightly_success "$nightly_rc"' in source),
    ]
    failed = 0
    for name, ok in required_integration:
        print(f"{'PASS' if ok else 'FAIL'} {name}")
        failed += not ok

    with tempfile.TemporaryDirectory(prefix="chuwi-failclosed-") as temp_name:
        tmp = Path(temp_name)
        (tmp / "harness.sh").write_text(HARNESS, encoding="utf-8")
        (tmp / "harness.sh").chmod(0o755)
        cases = [
            ("success_control", 0, False),
            ("nightly_failure", 27, True),
            ("packaging_failure", 0, True),
            ("module_failure", 0, True),
            ("zip_reextract_failure", 0, True),
        ]
        results = []
        for mode, nightly_rc, expected_nonzero in cases:
            record = run_case(tmp, helper, mode, nightly_rc, expected_nonzero)
            results.append(record)
            marker = "PASS" if record["pass"] else "FAIL"
            print(f"{marker} dynamic-{mode} exit={record['exit_code']}")
            if not record["pass"]:
                failed += 1
        mirror_record = run_live_noise_mirror_case(tmp, helper)
        results.append(mirror_record)
        print(f"{'PASS' if mirror_record['pass'] else 'FAIL'} dynamic-live-noise-mirror exit={mirror_record['exit_code']}")
        if not mirror_record["pass"]:
            failed += 1
        report = {
            "test": "production-build-fail-closed-dynamic",
            "helper": str(helper),
            "production_runner": str(runner),
            "cases": results,
            "failed": failed,
            "status": "PASS" if failed == 0 else "FAIL",
        }
        if args.evidence_dir:
            args.evidence_dir.mkdir(parents=True, exist_ok=True)
            (args.evidence_dir / "production-build-failclosed-results.json").write_text(
                json.dumps(report, indent=2) + "\n", encoding="utf-8"
            )
            for record in results:
                stem = f"production-build-failclosed-{record['mode']}"
                (args.evidence_dir / f"{stem}.stdout").write_text(
                    str(record["stdout"]), encoding="utf-8"
                )
                (args.evidence_dir / f"{stem}.stderr").write_text(
                    str(record["stderr"]), encoding="utf-8"
                )
                (args.evidence_dir / f"{stem}.exit-code").write_text(
                    str(record["exit_code"]) + "\n", encoding="utf-8"
                )
                (args.evidence_dir / f"{stem}.command.json").write_text(
                    json.dumps(record["command"]) + "\n", encoding="utf-8"
                )
    print(f"PRODUCTION_BUILD_FAIL_CLOSED={'PASS' if failed == 0 else 'FAIL'}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
