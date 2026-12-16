#!/usr/bin/env python3
"""Run exact-target replay and every production host gate with durable evidence.

The script intentionally returns nonzero if any gate fails. It records each
command, stdout, stderr, and exit status under the requested log directory.
The resulting exact-target checkout is shared with the OpenIndiana VM build;
that guest build consumes the same already-replayed tree and does not replay a
second, potentially different source copy.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shlex
import subprocess
import sys
import io
import tarfile
from typing import Any

EXPECTED_COMMIT = "c893fd03ad8b8be59f62b9f3a1573835ff5b1b67"
EXPECTED_TREE = "9d4100ed5e07833d4ccabb21341749c11dbfb6ee"
EXPECTED_PATCH_25 = "e0f9ccd8277df8a1afdf11cc8392e70e9ed8f94e0a3ab6c696d9e7acf6072c9d"
EXPECTED_PATCH_26 = "6a56e86d0b22f11bc698daf853e27ce71a81709bab1553e226e7b5926e0e1502"
EXPECTED_PATCH_27 = "4a51288d3b034e62dafe6e911f1d68a88ecb37dee1b4483f5d61081fbb5395fd"
EXPECTED_PATCH_28 = "314585b66d59cfa57e90b1dab6d8622326e74019379a9aeada9e5ea03eaa4358"
EXPECTED_PATCH_29 = "3e6639c608d9157f9f20474e8aefe465c0cf0cab711b02e716405615510a24da"
EXPECTED_PATCH_29_GZIP = "bdb36b8880a7f383b024c808666cb03957eacfcf7b5a63f54c716aa8c05b9a94"
EXPECTED_PATCH_30 = "fa01dd4c18424c318aac91b655b099fa7817e392608455609c0eef4ad8b23348"
EXPECTED_PATCH_30_GZIP = "2fb95f220a85dc4e1d61b97b0e22aa3270ee216e84173bb70f958f02c282310f"
EXPECTED_PATCH_31 = "4e0d8ee46470b41a5102cb728ddfe9c593cd13628a4993088efd0ca46287376b"
EXPECTED_PATCH_32 = "f19046ead4bb1e5a9383aa3a38f307ff65f0996a4578b08124612524a2e11c38"
EXPECTED_P1_P26_MANIFEST = "16b57630c6db557ddc92ac53f9dc39f5a4314f85b795f8b36caf183f1b20cc5d"
EXPECTED_P1_P28_MANIFEST = "b08aa4960bd313c76299d6000642006051c5e4d2a9fa7dbcf93cd880b60e9dfb"
EXPECTED_P1_P29_MANIFEST = "fb00e53128b703fa8789414113c7a6a8b39fc95696d0ce08e155adc9b5be62dd"
EXPECTED_P1_P30_MANIFEST = "8300fbc0912a351907e7355f70ebd5ffd8843ec568851e997374cab38d589bd2"
EXPECTED_MANIFEST = "d4890cab9b3f8e3f289a6087889bd15e6dd1b4bdb7a7b981568fa9f9df6bb6f7"
EXPECTED_RUNTIME_TEST_BUNDLE = "04bf279f8fb754d5e7c0deb92d9e1a7317efe59ce533f7cb37dc4db3686ea197"
EXPECTED_FORENSIC_DOSSIER = "e0d8c289c1cb05bb86f2a2e5fd5bbe4380d748f23ee30ceafae4038c5a7e3575"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def write_text(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8")


def run_logged(
    label: str,
    command: list[str],
    cwd: Path,
    log_dir: Path,
    expected_marker: str | None = None,
    expected_pass_lines: int | None = None,
) -> dict[str, Any]:
    base = log_dir / label
    command_text = shlex.join(command)
    write_text(base.with_suffix(".command.txt"), f"cwd={cwd}\n{command_text}\n")
    result = subprocess.run(
        command,
        cwd=cwd,
        text=True,
        capture_output=True,
        check=False,
        env=os.environ.copy(),
    )
    write_text(base.with_suffix(".stdout"), result.stdout)
    write_text(base.with_suffix(".stderr"), result.stderr)
    write_text(base.with_suffix(".exit-code"), f"{result.returncode}\n")

    contract_error = None
    if result.returncode == 0 and expected_marker and expected_marker not in result.stdout:
        contract_error = f"missing expected output marker: {expected_marker}"
    if result.returncode == 0 and expected_pass_lines is not None:
        count = len(re.findall(r"(?m)^PASS(?:\s|$)", result.stdout))
        if count != expected_pass_lines:
            contract_error = (
                f"expected {expected_pass_lines} PASS lines, found {count}"
            )
    final_ok = result.returncode == 0 and contract_error is None
    summary = {
        "label": label,
        "command": command_text,
        "cwd": str(cwd),
        "exit_code": result.returncode,
        "ok": final_ok,
        "expected_marker": expected_marker,
        "expected_pass_lines": expected_pass_lines,
        "contract_error": contract_error,
        "stdout_file": str(base.with_suffix(".stdout")),
        "stderr_file": str(base.with_suffix(".stderr")),
        "exit_file": str(base.with_suffix(".exit-code")),
    }
    status = "PASS" if final_ok else "FAIL"
    print(f"{status} {label} EXIT={result.returncode}")
    if contract_error:
        print(f"CONTRACT_FAILURE {label}: {contract_error}", file=sys.stderr)
    return summary


def git_value(target: Path, *args: str) -> str:
    return subprocess.check_output(
        ["git", "-C", str(target), *args], text=True
    ).strip()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--production-root", type=Path, required=True)
    parser.add_argument("--target-root", type=Path, required=True)
    parser.add_argument("--log-dir", type=Path, required=True)
    parser.add_argument("--driver-overlay", type=Path, required=True)
    parser.add_argument("--clone-url", default="https://github.com/illumos/illumos-gate.git")
    parser.add_argument("--reuse-target", action="store_true",
                        help="verify and reuse an existing clean exact-target clone (local testing only)")
    args = parser.parse_args()

    production = args.production_root.resolve()
    target = args.target_root.resolve()
    log_dir = args.log_dir.resolve()
    overlay = args.driver_overlay.resolve()
    log_dir.mkdir(parents=True, exist_ok=True)
    target.parent.mkdir(parents=True, exist_ok=True)

    summaries: list[dict[str, Any]] = []
    failures: list[str] = []

    manifest = production / "patches/SHA256SUMS-PATCH-SERIES-0001-0032.txt"
    legacy_manifest_p1p31 = production / "patches/SHA256SUMS-PATCH-SERIES-0001-0031.txt"
    legacy_manifest_p1p30 = production / "patches/SHA256SUMS-PATCH-SERIES-0001-0030.txt"
    legacy_manifest = production / "patches/SHA256SUMS-PATCH-SERIES-0001-0029.txt"
    legacy_manifest_p1p28 = production / "patches/SHA256SUMS-PATCH-SERIES-0001-0028.txt"
    legacy_manifest_p1p26 = production / "patches/SHA256SUMS-PATCH-SERIES-0001-0026.txt"
    patch25 = production / "patches/0025-designware-256-limit-and-execution-diagnostics.patch"
    patch26 = production / "patches/0026-designware-long-read-single-transaction.patch"
    patch27 = production / "patches/0027-designware-rxflr-snapshot-accounting.patch"
    patch28 = production / "patches/0028-designware-stop-recovery-and-post-error-transaction.patch"
    patch29 = production / "patches/0029-designware-interrupt-lifecycle-and-runtime-diagnostics.patch"
    patch29_gzip = production / "patches/bootstrap/build67-p29.patch.gz"
    patch30_gzip = production / "patches/bootstrap/build67-p30.patch.gz"
    patch30 = production / "patches/0030-start-det-forensic-snapshots.patch"
    patch31 = production / "patches/0031-lpss-recovery-request-id-buildfix.patch"
    patch32 = production / "patches/0032-lpss-conditional-snapshot-publication.patch"
    dossier = production / "evidence/BUILD66-FORENSIC-RECONCILIATION-P1-P30.md"
    checks = {
        "canonical_manifest_sha256": (manifest, EXPECTED_MANIFEST),
        "historical_p1_p31_manifest_sha256": (legacy_manifest_p1p31, "80d97c9cc5406e0111f15a1063afc709423e64ab64b7f11a43ce66342603aaf7"),
        "patch_0032_sha256": (patch32, EXPECTED_PATCH_32),
        "historical_p1_p30_manifest_sha256": (legacy_manifest_p1p30, EXPECTED_P1_P30_MANIFEST),
        "patch_0031_sha256": (patch31, EXPECTED_PATCH_31),
        "historical_p1_p29_manifest_sha256": (legacy_manifest, EXPECTED_P1_P29_MANIFEST),
        "historical_p1_p28_manifest_sha256": (legacy_manifest_p1p28, EXPECTED_P1_P28_MANIFEST),
        "historical_p1_p26_manifest_sha256": (legacy_manifest_p1p26, EXPECTED_P1_P26_MANIFEST),
        "patch_0025_sha256": (patch25, EXPECTED_PATCH_25),
        "patch_0026_sha256": (patch26, EXPECTED_PATCH_26),
        "patch_0027_sha256": (patch27, EXPECTED_PATCH_27),
        "patch_0028_sha256": (patch28, EXPECTED_PATCH_28),
        "patch_0029_gzip_sha256": (patch29_gzip, EXPECTED_PATCH_29_GZIP),
        "patch_0030_gzip_sha256": (patch30_gzip, EXPECTED_PATCH_30_GZIP),
        "build66_forensic_dossier_sha256": (dossier, EXPECTED_FORENSIC_DOSSIER),
    }
    for label, (path, expected) in checks.items():
        if not path.is_file():
            failures.append(f"{label}: file missing: {path}")
        else:
            actual = sha256(path)
            if actual != expected:
                failures.append(f"{label}: expected {expected}, got {actual}")
            write_text(log_dir / f"{label}.txt", f"expected={expected}\nactual={actual}\n")

    if manifest.is_file() and legacy_manifest_p1p31.is_file() and legacy_manifest.is_file() and legacy_manifest_p1p28.is_file() and legacy_manifest_p1p30.is_file():
        canonical_rows = manifest.read_text(encoding="utf-8").splitlines()
        historical_p1p31_rows = legacy_manifest_p1p31.read_text(encoding="utf-8").splitlines()
        historical_rows = legacy_manifest.read_text(encoding="utf-8").splitlines()
        historical_p1p28_rows = legacy_manifest_p1p28.read_text(encoding="utf-8").splitlines()
        historical_p1p26_rows = legacy_manifest_p1p26.read_text(encoding="utf-8").splitlines()
        historical_p1p30_rows = legacy_manifest_p1p30.read_text(encoding="utf-8").splitlines()
        if canonical_rows[:31] != historical_p1p31_rows or len(canonical_rows) != 32:
            failures.append("P1-P31 rows changed or canonical P1-P32 row count is not 32")
        if historical_p1p31_rows[:30] != historical_p1p30_rows or len(historical_p1p31_rows) != 31:
            failures.append("historical P1-P31 manifest prefix changed")
        if canonical_rows[:29] != historical_rows:
            failures.append("P1-P29 rows changed inside canonical P1-P31 manifest")
        if historical_rows[:28] != historical_p1p28_rows:
            failures.append("historical P1-P28 manifest prefix changed")
        if historical_p1p28_rows[:26] != historical_p1p26_rows:
            failures.append("historical P1-P26 manifest prefix changed")
        write_text(log_dir / "p1-p29-manifest-prefix.txt",
                   "historical_rows={}\\ncanonical_rows={}\\nprefix_unchanged={}\\n".format(
                       len(historical_rows), len(canonical_rows),
                       canonical_rows[:29] == historical_rows))

    if failures:
        write_text(log_dir / "preflight-failures.txt", "\n".join(failures) + "\n")
        return 2

    if args.reuse_target:
        if not (target / ".git").exists():
            failures.append(f"--reuse-target requires a Git checkout: {target}")
            write_text(log_dir / "preflight-failures.txt", "\n".join(failures) + "\n")
            return 2
        pre_head = git_value(target, "rev-parse", "HEAD")
        pre_tree = git_value(target, "rev-parse", "HEAD^{tree}")
        pre_shallow = git_value(target, "rev-parse", "--is-shallow-repository")
        pre_status = git_value(target, "status", "--porcelain")
        if (pre_head, pre_tree, pre_shallow, pre_status) != (
            EXPECTED_COMMIT, EXPECTED_TREE, "false", ""
        ):
            failures.append(
                f"--reuse-target refused non-clean/non-exact clone: HEAD={pre_head} "
                f"TREE={pre_tree} SHALLOW={pre_shallow} STATUS={pre_status!r}"
            )
            write_text(log_dir / "preflight-failures.txt", "\n".join(failures) + "\n")
            return 2
        reuse = run_logged(
            "01-verify-reused-exact-target",
            ["git", "status", "--porcelain"], target, log_dir,
            expected_marker=None,
        )
        summaries.append(reuse)
        if not reuse["ok"]:
            failures.append("existing exact-target clone verification failed")
            write_text(log_dir / "preflight-summary.json", json.dumps({"results": summaries, "failures": failures}, indent=2) + "\n")
            return 1
    else:
        if target.exists():
            failures.append(f"refusing to overwrite existing target path: {target}")
            write_text(log_dir / "preflight-failures.txt", "\n".join(failures) + "\n")
            return 2
        clone = run_logged(
            "01-clone-exact-target",
            ["git", "clone", "--no-checkout", args.clone_url, str(target)],
            target.parent,
            log_dir,
        )
        summaries.append(clone)
        if not clone["ok"]:
            failures.append("exact-target git clone failed")
            write_text(log_dir / "preflight-summary.json", json.dumps({"results": summaries, "failures": failures}, indent=2) + "\n")
            return 1

    checkout = run_logged(
        "02-checkout-pinned-target",
        ["git", "checkout", "--detach", EXPECTED_COMMIT],
        target,
        log_dir,
    )
    summaries.append(checkout)
    if not checkout["ok"]:
        failures.append("pinned target checkout failed")
        write_text(log_dir / "preflight-summary.json", json.dumps({"results": summaries, "failures": failures}, indent=2) + "\n")
        return 1

    head = git_value(target, "rev-parse", "HEAD")
    tree = git_value(target, "rev-parse", "HEAD^{tree}")
    shallow = git_value(target, "rev-parse", "--is-shallow-repository")
    status = git_value(target, "status", "--porcelain")
    identity = (
        f"ILLUMOS_COMMIT={head}\nILLUMOS_TREE={tree}\n"
        f"ILLUMOS_SHALLOW={shallow}\nPATCH_0025_SHA256={EXPECTED_PATCH_25}\n"
        f"PATCH_0026_SHA256={EXPECTED_PATCH_26}\n"
        f"PATCH_0027_SHA256={EXPECTED_PATCH_27}\n"
        f"PATCH_0028_SHA256={EXPECTED_PATCH_28}\n"
        f"PATCH_0029_SHA256={EXPECTED_PATCH_29}\n"
        f"PATCH_0030_SHA256={EXPECTED_PATCH_30}\n"
        f"PATCH_0031_SHA256={EXPECTED_PATCH_31}\n"
        f"PATCH_0032_SHA256={EXPECTED_PATCH_32}\n"
        f"PATCH_MANIFEST_SHA256={EXPECTED_MANIFEST}\n"
    )
    write_text(log_dir / "source-identity.txt", identity)
    if head != EXPECTED_COMMIT or tree != EXPECTED_TREE or shallow != "false" or status:
        failures.append(
            f"target identity/cleanliness failure: HEAD={head} TREE={tree} "
            f"SHALLOW={shallow} STATUS={status!r}"
        )
        write_text(log_dir / "preflight-failures.txt", "\n".join(failures) + "\n")
        return 1

    prepare = run_logged(
        "03-prepare-and-validate-patches",
        [sys.executable, str(production / "build/prepare-patches.py")],
        production.parent,
        log_dir,
        expected_marker="PATCH_MANIFEST_AND_SYNTAX_PREFLIGHT=PASS",
    )
    summaries.append(prepare)
    if not prepare["ok"]:
        failures.append("patch preparation or 32-entry manifest validation failed")
        write_text(log_dir / "preflight-summary.json", json.dumps({"results": summaries, "failures": failures}, indent=2) + "\n")
        return 1

    if not patch29.is_file() or sha256(patch29) != EXPECTED_PATCH_29:
        failures.append("PATCH 0029 raw patch was not restored with the expected SHA-256")
        write_text(log_dir / "preflight-failures.txt", "\\n".join(failures) + "\\n")
        return 1
    if not patch30.is_file() or sha256(patch30) != EXPECTED_PATCH_30:
        failures.append("PATCH 0030 raw patch was not restored with the expected SHA-256")
        write_text(log_dir / "preflight-failures.txt", "\\n".join(failures) + "\\n")
        return 1
    if not patch31.is_file() or sha256(patch31) != EXPECTED_PATCH_31:
        failures.append("PATCH 0031 raw patch is missing or has the wrong SHA-256")
        write_text(log_dir / "preflight-failures.txt", "\\n".join(failures) + "\\n")
        return 1
    write_text(log_dir / "patch_0029_sha256.txt",
               f"expected={EXPECTED_PATCH_29}\\nactual={sha256(patch29)}\\n")
    write_text(log_dir / "patch_0030_sha256.txt",
               f"expected={EXPECTED_PATCH_30}\\nactual={sha256(patch30)}\\n")
    write_text(log_dir / "patch_0031_sha256.txt",
               f"expected={EXPECTED_PATCH_31}\\nactual={sha256(patch31)}\\n")
    write_text(log_dir / "patch_0032_sha256.txt",
               f"expected={EXPECTED_PATCH_32}\\nactual={sha256(patch32)}\\n")

    replay_log = log_dir / "04-exact-target-replay-0001-0032.patch-application.log"
    replay = run_logged(
        "04-exact-target-replay-0001-0032",
        [sys.executable, str(production / "build/apply-patch-series.py"),
         "replay", str(target), str(production), str(replay_log)],
        production.parent,
        log_dir,
        expected_marker="PATCH_SERIES_REPLAY=PASS",
    )
    summaries.append(replay)
    if not replay["ok"]:
        failures.append("exact-target patch replay failed")
        write_text(log_dir / "preflight-summary.json", json.dumps({"results": summaries, "failures": failures}, indent=2) + "\n")
        return 1

    if git_value(target, "rev-parse", "HEAD") != EXPECTED_COMMIT or \
       git_value(target, "rev-parse", "HEAD^{tree}") != EXPECTED_TREE:
        failures.append("patch replay changed immutable base commit/tree")
        write_text(log_dir / "preflight-summary.json", json.dumps({"results": summaries, "failures": failures}, indent=2) + "\n")
        return 1

    tests = production / "tests"
    py = sys.executable

    # Use the preserved single archive; no chunked/base64 reconstruction.
    runtime_archive = tests / "build67-runtime-regressions.tar.gz"
    if not runtime_archive.is_file():
        failures.append(f"runtime regression archive missing: {runtime_archive}")
        write_text(log_dir / "preflight-failures.txt", "\\n".join(failures) + "\\n")
        return 2
    runtime_sha = sha256(runtime_archive)
    if runtime_sha != EXPECTED_RUNTIME_TEST_BUNDLE:
        failures.append(
            f"runtime regression archive SHA mismatch: expected {EXPECTED_RUNTIME_TEST_BUNDLE}, got {runtime_sha}"
        )
        write_text(log_dir / "preflight-failures.txt", "\\n".join(failures) + "\\n")
        return 2
    runtime_root = (
        log_dir.parent / "build68-followup-preflight" / "build67-runtime-tests"
    ).resolve()
    try:
        runtime_root.relative_to(log_dir)
    except ValueError:
        pass
    else:
        raise SystemExit(
            "runtime-test extraction root must be outside the uploaded log directory"
        )
    runtime_root.mkdir(parents=True, exist_ok=True)
    with tarfile.open(runtime_archive, mode="r:gz") as runtime_tf:
        runtime_members = runtime_tf.getmembers()
        for member in runtime_members:
            rel = PurePosixPath(member.name.rstrip("/"))
            if (rel.is_absolute() or ".." in rel.parts or not rel.parts
                    or rel.parts[0] != "tests"
                    or not (member.isfile() or member.isdir())):
                raise SystemExit(f"unsafe runtime-test bundle member: {member.name}")
        runtime_tf.extractall(runtime_root, members=runtime_members, filter="data")
    runtime_file_count = sum(1 for member in runtime_members if member.isfile())
    write_text(log_dir / "runtime-test-bundle-identity.txt",
               f"RUNTIME_TEST_BUNDLE_SHA256={runtime_sha}\\nRUNTIME_TEST_FILES={runtime_file_count}\\n")
    required_runtime = (
        "test-p27-runtime-race.py", "test-p29-runtime-regressions.py",
        "test-p30-runtime-regressions.py",
        "dw-harness-fifo-runtime.c", "dw_i2c_exec-p26-negative.c",
        "b-retarget-p29-harness.c", "ab-recovery-harness.c",
    )
    missing_runtime = [
        name for name in required_runtime if not (runtime_root / "tests" / name).is_file()
    ]
    if missing_runtime:
        raise SystemExit(f"runtime regression bundle missing files: {missing_runtime}")
    write_text(log_dir / "runtime-test-bundle-identity.txt",
               f"RUNTIME_TEST_BUNDLE_SHA256={runtime_sha}\\nRUNTIME_TEST_FILES={runtime_file_count}\\n")
    commands: list[tuple[str, list[str], str | None, int | None]] = [
        ("05-lpss-locking-regression", [py, str(tests / "test-lpss-locking.py"),
         "--source", str(target / "usr/src/uts/intel/intel_lpss_i2c/intel_lpss_i2c.c")],
         "LPSS_LOCKING_REGRESSION=PASS", 12),
        ("05b-lpss-locking-negative-control", [py, str(tests / "test-lpss-locking.py"),
         "--source", str(tests / "fixtures/intel_lpss_i2c.pre-locking-fix.c"),
         "--expect-race"], "NEGATIVE_CONTROL_LPSS_UNLOCKED_SHARED_READ=DETECTED", None),
        ("06-source-blockers", [py, str(tests / "check-source-blockers.py"), str(production)],
         "SOURCE_BLOCKER_REGRESSIONS=PASS", None),
        ("06b-source-blocker-omission-negative-control", [py,
         str(tests / "test-source-blocker-omission-negative.py"), str(production)],
         "SOURCE_BLOCKER_NEGATIVE_CONTROL=PASS", None),
        ("07-firmware-descriptor-contract", [py, str(tests / "check-firmware-descriptor-contract.py"), str(production)],
         None, None),
        ("08-acpi-pnp-id-match", [py, str(tests / "check-acpi-pnp-id-match.py"), str(production)],
         None, None),
        ("09-designware-probe-diagnostics", [py, str(tests / "test-dw-i2c-probe-diagnostics.py"), str(production)],
         "DW_I2C_PROBE_DIAGNOSTICS=PASS", 20),
        ("10-provider-v2-contract", [py, str(tests / "test-provider-v2.py"), str(target)],
         "PROVIDER_ABI_V2_CONTRACT=PASS", 25),
        ("11-mapfile-export", [py, str(tests / "test-mapfile-export.py"), str(target)],
         "I2C_MAPFILE_TAGGED_EXPORT=PASS", 9),
        ("12-host-c-harnesses", [py, str(tests / "test-host-c-harnesses.py"), str(target)],
         "HOST_C_HARNESSES=PASS", None),
        ("13-designware-executor-harness", [py, str(tests / "test-dw-i2c-executor.py"),
         "--kernel-root", str(target)], "RUN_EXIT=0", 49),
        ("13a-p27-runtime-fifo-race", [py,
         str(runtime_root / "tests/test-p27-runtime-race.py"),
         "--kernel-root", str(target), "--production-root", str(runtime_root)],
         "P27_RUNTIME_FIFO_RACE_REGRESSION=PASS", None),
        ("13b-p29-interrupt-lifecycle-and-recovery", [py,
         str(runtime_root / "tests/test-p29-runtime-regressions.py"),
         "--kernel-root", str(target), "--production-root", str(runtime_root)],
         "P29_B_AND_C_RUNTIME_REGRESSIONS=PASS", None),
        ("13c-p30-start-det-forensic-snapshots", [py,
         str(runtime_root / "tests/test-p30-runtime-regressions.py"),
         "--kernel-root", str(target), "--production-root", str(runtime_root)],
         "P30_A_B_C_RUNTIME_REGRESSIONS=PASS", None),
        ("13d-lpss-recovery-request-id-scope", [py,
         str(tests / "test-lpss-recovery-request-id.py"), str(target)],
         "LPSS_RECOVERY_REQUEST_ID_SCOPE=PASS", None),
        ("13e-p32-conditional-snapshot-policy", [py,
         str(tests / "test-lpss-snapshot-policy.py"), "--kernel-root", str(target)],
         "P32_SNAPSHOT_POLICY=PASS", None),
        ("13f-followup-workflow-contract", [py,
         str(tests / "test-build68-followup-workflow-contract.py"),
         "--workflow", str(production.parent / ".github/workflows/qualify-build68-followup.yml")],
         "FOLLOWUP_WORKFLOW_CONTRACT=PASS", None),
        ("14-negative-controls", [py, str(tests / "test-negative-controls.py"), str(target)],
         "NEGATIVE_CONTROLS=PASS", None),
        ("15-manifest-helper-contract", [py, str(tests / "test-manifest-replay-helper.py"),
         str(production / "build/apply-patch-series.py")],
         "MANIFEST_SYNTHETIC_32_PATCH_VALIDATE=PASS", None),
        ("15b-stop-recovery-regression", [py,
         str(tests / "run-stop-recovery-regression.py"),
         "--kernel-root", str(target), "--production-root", str(production),
         "--log-dir", str(log_dir / "stop-recovery"),
         "--work-dir", str(log_dir.parent / "build68-followup-preflight" / "stop-recovery-work")],
         "STOP_RECOVERY_REGRESSION=PASS", None),
        ("16-read-only-compile-compatibility", [py,
         str(production / "build/fix-illumos-kernel-compile.py"), str(target),
         str(overlay), str(log_dir / "compile-compatibility-details.txt")],
         "SOURCE_COMPAT_MUTATIONS=0", None),
        ("17-production-build-fail-closed", [py,
         str(tests / "test-production-build-failclosed.py"),
         "--production-root", str(production),
         "--evidence-dir", str(log_dir / "production-build-failclosed-evidence")],
         "PRODUCTION_BUILD_FAIL_CLOSED=PASS", None),
        ("17b-git-safe-directory-ownership", [py,
         str(tests / "test-git-safe-directory.py")],
         "GIT_SAFE_DIRECTORY_OWNERSHIP_REGRESSION=PASS", None),
        ("17c-git-safe-directory-ownership-repeat-2", [py,
         str(tests / "test-git-safe-directory.py")],
         "GIT_SAFE_DIRECTORY_OWNERSHIP_REGRESSION=PASS", None),
        ("17d-git-safe-directory-ownership-repeat-3", [py,
         str(tests / "test-git-safe-directory.py")],
         "GIT_SAFE_DIRECTORY_OWNERSHIP_REGRESSION=PASS", None),
        ("17e-git-safe-directory-assertion-cleanup-negative-control", [py,
         str(tests / "test-git-safe-directory.py"), "--verify-cleanup-negative-control"],
         "CLEANUP_NEGATIVE_CONTROL=PASS", None),
        ("17f-git-safe-directory-second-transition-cleanup-negative-control", [py,
         str(tests / "test-git-safe-directory.py"), "--verify-second-transition-negative-control"],
         "SECOND_TRANSITION_CLEANUP_NEGATIVE_CONTROL=PASS", None),
        ("17g-no-orphan-safe-directory-temp-directories", [py,
         str(tests / "test-git-safe-directory.py"), "--assert-no-orphan-temp-dirs"],
         "NO_ORPHAN_TEMPORARY_DIRECTORIES=PASS", None),
        ("17h-production-runner-git-cwd-contract", [py,
         str(tests / "test-git-safe-directory.py"), "--verify-production-runner-cwd-contract"],
         "PRODUCTION_RUNNER_GIT_CWD_CONTRACT=PASS", None),
        ("17i-build-log-path-sanitization", [py,
         str(tests / "test-build-log-path-sanitization.py"), str(production)],
         "BUILD_LOG_PATH_SANITIZATION=PASS", None),
        ("18-build68-workflow-contract", [py,
          str(tests / "test-build68-workflow-contract.py"),
          "--workflow", str(production.parent / ".github/workflows/build68-candidate-production.yml")],
          "BUILD68_WORKFLOW_CONTRACT=PASS", None),
        ("19-python-source-syntax", [py, "-c",
         "from pathlib import Path; root=Path(r'" + str(production) + "'); files=sorted(root.rglob('*.py')); [compile(p.read_text(encoding='utf-8'), str(p), 'exec') for p in files]; print('PYTHON_SYNTAX=PASS FILES=' + str(len(files)))"],
         "PYTHON_SYNTAX=PASS", None),
        ("20-shell-and-package-script-syntax", ["bash", "-n",
         str(production / "build/run-production-build.ksh"),
         str(production / "build/production-acceptance.ksh"),
         str(production / "package/install.sh"),
         str(production / "package/uninstall.sh"),
         str(production / "package/rollback.sh"),
         str(production / "package/verify-package.sh")], None, None),
        ("21-workflow-yaml-syntax", ["ruby", "-e",
         "require 'yaml'; ARGV.each { |p| YAML.parse_file(p) }; puts 'WORKFLOW_YAML_SYNTAX=PASS'",
         str(production.parent / ".github/workflows/build68-candidate-production.yml"),
         str(production.parent / ".github/workflows/qualify-build68-followup.yml")],
         "WORKFLOW_YAML_SYNTAX=PASS", None),
        ("22-required-release-files", [py, "-c",
         "from pathlib import Path; r=Path(r'" + str(production) + "'); paths=['patches/SHA256SUMS-PATCH-SERIES-0001-0031.txt','patches/SHA256SUMS-PATCH-SERIES-0001-0032.txt','patches/0032-lpss-conditional-snapshot-publication.patch','tests/test-lpss-snapshot-policy.py','tests/test-lpss-snapshot-policy.c','patches/SHA256SUMS-PATCH-SERIES-0001-0030.txt','patches/SHA256SUMS-PATCH-SERIES-0001-0029.txt','patches/SHA256SUMS-PATCH-SERIES-0001-0028.txt','patches/bootstrap/build67-p29.patch.gz','patches/bootstrap/build67-p30.patch.gz','patches/0030-start-det-forensic-snapshots.patch','patches/0031-lpss-recovery-request-id-buildfix.patch','tests/test-lpss-recovery-request-id.py','patches/0025-designware-256-limit-and-execution-diagnostics.patch','patches/0026-designware-long-read-single-transaction.patch','patches/0027-designware-rxflr-snapshot-accounting.patch','patches/0028-designware-stop-recovery-and-post-error-transaction.patch','patches/0029-designware-interrupt-lifecycle-and-runtime-diagnostics.patch','tests/build67-runtime-regressions.tar.gz','evidence/BUILD66-FORENSIC-RECONCILIATION-P1-P30.md','tests/stop-recovery-tests.tar.gz','tests/run-stop-recovery-regression.py','build/apply-patch-series.py','build/fix-illumos-kernel-compile.py','build/run-production-build.ksh','build/production-acceptance.ksh','tests/run-host-preflight.py','tests/test-lpss-locking.py','tests/test-production-build-failclosed.py','tests/test-git-safe-directory.py','tests/test-production-workflow-contract.py','tests/test-build68-workflow-contract.py','tests/run-build68-host-preflight.py','../.github/workflows/build68-candidate-production.yml','../.github/workflows/qualify-build68-candidate.yml','../.github/workflows/qualify-build68-followup.yml','tests/check-build68-artifact-scope.py','tests/test-build68-artifact-scope.py','tests/test-build68-followup-workflow-contract.py','tests/test-build-log-path-sanitization.py','build/normalize-build-logs.py','package/install.sh','package/uninstall.sh','package/rollback.sh','package/verify-package.sh']; missing=[x for x in paths if not (r/x).is_file()]; print('REQUIRED_RELEASE_FILES=' + ('FAIL ' + ','.join(missing) if missing else 'PASS count=' + str(len(paths)))); raise SystemExit(bool(missing))"],
         "REQUIRED_RELEASE_FILES=PASS", None),
        ("23-artifact-scope-regression", [py,
         str(tests / "test-build68-artifact-scope.py"),
         "--guard", str(tests / "check-build68-artifact-scope.py"),
         "--workflow", str(production.parent / ".github/workflows/qualify-build68-followup.yml")],
         "ARTIFACT_SCOPE_REGRESSION=PASS", None),
        ("23-target-diff-check", ["git", "diff", "--check"], None, None),
    ]

    for label, command, marker, pass_lines in commands:
        cwd = production.parent
        if label == "23-target-diff-check":
            command = ["git", "-C", str(target), "diff", "--check"]
        result = run_logged(label, command, cwd, log_dir,
                            expected_marker=marker, expected_pass_lines=pass_lines)
        summaries.append(result)
        if not result["ok"]:
            failures.append(label)

    # Preserve the final tracked/untracked inventory for release review.
    status_result = run_logged(
        "24-target-status", ["git", "status", "--short"], target, log_dir
    )
    summaries.append(status_result)
    if not status_result["ok"]:
        failures.append("target status collection failed")

    patch_count = len(re.findall(r"(?m)^PASS \d{4}/", replay_log.read_text(encoding="utf-8")))
    if patch_count != 32:
        failures.append(f"exact replay log has {patch_count} PASS records, expected 32")

    result_obj = {
        "target_commit": head,
        "target_tree": tree,
        "target_shallow": shallow,
        "patch_series_count": patch_count,
        "patch_0025_sha256": sha256(patch25),
        "patch_0026_sha256": sha256(patch26),
        "patch_0027_sha256": sha256(patch27),
        "patch_0028_sha256": sha256(patch28),
        "patch_0029_sha256": sha256(patch29),
        "patch_0030_sha256": sha256(patch30),
        "patch_0031_sha256": sha256(patch31),
        "patch_0032_sha256": sha256(patch32),
        "manifest_sha256": sha256(manifest),
        "results": summaries,
        "failures": failures,
        "host_preflight": "PASS" if not failures else "FAIL",
    }
    write_text(log_dir / "preflight-summary.json", json.dumps(result_obj, indent=2) + "\n")
    write_text(
        log_dir / "preflight-summary.txt",
        "\n".join([
            f"HOST_PREFLIGHT={'PASS' if not failures else 'FAIL'}",
            f"PATCH_SERIES_COUNT={patch_count}",
            f"PATCH_0030_SHA256={result_obj['patch_0030_sha256']}",
            f"PATCH_0031_SHA256={result_obj['patch_0031_sha256']}",
            f"PATCH_0032_SHA256={result_obj['patch_0032_sha256']}",
            f"PATCH_0025_SHA256={result_obj['patch_0025_sha256']}",
            f"PATCH_0026_SHA256={result_obj['patch_0026_sha256']}",
            f"PATCH_0027_SHA256={result_obj['patch_0027_sha256']}",
            f"PATCH_0028_SHA256={result_obj['patch_0028_sha256']}",
            f"PATCH_0029_SHA256={result_obj['patch_0029_sha256']}",
            f"PATCH_0030_SHA256={result_obj['patch_0030_sha256']}",
            f"PATCH_MANIFEST_SHA256={result_obj['manifest_sha256']}",
            f"TEST_COMMANDS={len(summaries)}",
            f"FAILED_COMMANDS={len(failures)}",
            *(f"FAILURE={failure}" for failure in failures),
        ]) + "\n",
    )
    for failure in failures:
        print(f"HOST_PREFLIGHT_FAILURE={failure}", file=sys.stderr)
        for record in summaries:
            if record.get("label") == failure:
                for kind in ("stdout_file", "stderr_file"):
                    path = Path(str(record.get(kind, "")))
                    if path.is_file():
                        print(f"FAILED_GATE_{failure}_{kind.upper()}_BEGIN")
                        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
                        for line in lines[-160:]:
                            print(line)
                        print(f"FAILED_GATE_{failure}_{kind.upper()}_END")
    if failures:
        return 1
    print("PATCH_SERIES_COUNT=32")
    print("PATCH_SERIES_REPLAY=PASS")
    print("HOST_PREFLIGHT=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
