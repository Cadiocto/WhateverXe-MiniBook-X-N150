#!/usr/bin/env python3
"""Regression tests for the fail-closed Build68 evidence upload scope."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile

MAX_FILES = 1000
MAX_BYTES = 25 * 1024 * 1024
PREVIOUS_FILE_COUNT = 147322
PREVIOUS_TOTAL_BYTES = 627200715


def require(condition: bool, label: str, detail: str = "") -> None:
    if not condition:
        raise SystemExit("FAIL " + label + (": " + detail if detail else ""))
    print("PASS " + label)


def invoke(
    guard: Path, upload: Path, runtime: Path, stop_recovery: Path,
    output_path: Path | None = None
) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env.pop("GITHUB_OUTPUT", None)
    if output_path is not None:
        env["GITHUB_OUTPUT"] = str(output_path)
    return subprocess.run(
        [sys.executable, str(guard), "--upload-root", str(upload),
         "--runtime-root", str(runtime), "--stop-recovery-root", str(stop_recovery)],
        text=True, capture_output=True, check=False, env=env,
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--guard", type=Path, required=True)
    parser.add_argument("--workflow", type=Path, required=True)
    args = parser.parse_args()
    guard = args.guard.resolve()
    workflow = args.workflow.read_text(encoding="utf-8")
    stop_runner = (guard.parent / "run-stop-recovery-regression.py").read_text(encoding="utf-8")
    host_preflight = (guard.parent / "run-build68-host-preflight.py").read_text(encoding="utf-8")

    with tempfile.TemporaryDirectory(prefix="build68-artifact-scope-") as temp_name:
        base = Path(temp_name)
        external_runtime = base / "build68-followup-preflight" / "build67-runtime-tests"
        external_runtime.mkdir(parents=True)
        external_stop_recovery = base / "build68-followup-preflight" / "stop-recovery-work"
        external_stop_recovery.mkdir(parents=True)

        compact = base / "compact-logs"
        compact.mkdir()
        (compact / "preflight-summary.txt").write_text(
            "HOST_PREFLIGHT=PASS\nFAILED_COMMANDS=0\n", encoding="utf-8"
        )
        (compact / "host-preflight.stdout").write_text("compact evidence\n", encoding="utf-8")
        compact_output = base / "compact-output.txt"
        compact_output.write_text("", encoding="utf-8")
        compact_result = invoke(guard, compact, external_runtime, external_stop_recovery, compact_output)
        require(compact_result.returncode == 0 and
                "ARTIFACT_SCOPE=PASS" in compact_result.stdout and
                "ARTIFACT_SCOPE_FILE_COUNT=2" in compact_result.stdout and
                compact_output.read_text(encoding="utf-8") == "upload_allowed=true\n",
                "compact evidence fixture passes and explicitly allows upload",
                compact_result.stdout + compact_result.stderr)

        boundary = base / "exact-boundary"
        boundary.mkdir()
        for index in range(MAX_FILES - 1):
            (boundary / f"empty-{index:04d}").write_bytes(b"")
        with (boundary / "payload.bin").open("wb") as stream:
            stream.truncate(MAX_BYTES)
        boundary_result = invoke(guard, boundary, external_runtime, external_stop_recovery)
        require(boundary_result.returncode == 0 and
                f"ARTIFACT_SCOPE_FILE_COUNT={MAX_FILES}" in boundary_result.stdout and
                f"ARTIFACT_SCOPE_TOTAL_BYTES={MAX_BYTES}" in boundary_result.stdout and
                "ARTIFACT_SCOPE=PASS" in boundary_result.stdout,
                "exact 1000-file and 25-MiB boundary passes",
                boundary_result.stdout + boundary_result.stderr)

        too_many = base / "too-many-files"
        too_many.mkdir()
        for index in range(MAX_FILES + 1):
            (too_many / f"empty-{index:04d}").write_bytes(b"")
        too_many_output = base / "too-many-output.txt"
        too_many_output.write_text("", encoding="utf-8")
        too_many_result = invoke(guard, too_many, external_runtime, external_stop_recovery, too_many_output)
        require(too_many_result.returncode != 0 and
                too_many_output.read_text(encoding="utf-8") == "" and
                f"ARTIFACT_SCOPE_FILE_COUNT={MAX_FILES + 1}" in too_many_result.stdout and
                "ARTIFACT_SCOPE=FAIL" in too_many_result.stdout and
                "exceeds 1000" in too_many_result.stderr,
                "file-count overflow is rejected",
                too_many_result.stdout + too_many_result.stderr)

        too_large = base / "too-large"
        too_large.mkdir()
        with (too_large / "payload.bin").open("wb") as stream:
            stream.truncate(MAX_BYTES + 1)
        too_large_result = invoke(guard, too_large, external_runtime, external_stop_recovery)
        require(too_large_result.returncode != 0 and
                f"ARTIFACT_SCOPE_TOTAL_BYTES={MAX_BYTES + 1}" in too_large_result.stdout and
                "ARTIFACT_SCOPE=FAIL" in too_large_result.stdout and
                f"exceeds {MAX_BYTES}" in too_large_result.stderr,
                "aggregate-size overflow is rejected",
                too_large_result.stdout + too_large_result.stderr)

        previous_scope = base / "previous-oversized-upload"
        previous_scope.mkdir()
        for index in range(PREVIOUS_FILE_COUNT - 1):
            (previous_scope / f"empty-{index:06d}").write_bytes(b"")
        with (previous_scope / "previous-upload.bin").open("wb") as stream:
            stream.truncate(PREVIOUS_TOTAL_BYTES)
        previous_result = invoke(guard, previous_scope, external_runtime, external_stop_recovery)
        require(previous_result.returncode != 0 and
                f"ARTIFACT_SCOPE_FILE_COUNT={PREVIOUS_FILE_COUNT}" in previous_result.stdout and
                f"ARTIFACT_SCOPE_TOTAL_BYTES={PREVIOUS_TOTAL_BYTES}" in previous_result.stdout and
                "ARTIFACT_SCOPE=FAIL" in previous_result.stdout,
                "previous 147322-file and 627200715-byte upload is rejected",
                previous_result.stdout + previous_result.stderr)

        symlink_upload = base / "compact-logs-symlink"
        symlink_upload.symlink_to(compact, target_is_directory=True)
        symlink_result = invoke(guard, symlink_upload, external_runtime, external_stop_recovery)
        require(symlink_result.returncode != 0 and
                "ARTIFACT_SCOPE=FAIL" in symlink_result.stdout and
                "upload root is not a real directory" in symlink_result.stderr,
                "symlink upload root is rejected",
                symlink_result.stdout + symlink_result.stderr)

        runtime_inside = compact / "build68-followup-preflight" / "build67-runtime-tests"
        runtime_inside.mkdir(parents=True)
        inside_result = invoke(guard, compact, runtime_inside, external_stop_recovery)
        require(inside_result.returncode != 0 and
                "ARTIFACT_SCOPE_RUNTIME_OUTSIDE_UPLOAD=FAIL" in inside_result.stdout and
                "ARTIFACT_SCOPE=FAIL" in inside_result.stdout,
                "expanded runtime tree inside upload root is rejected",
                inside_result.stdout + inside_result.stderr)

        stop_inside = compact / "build68-followup-preflight" / "stop-recovery-work"
        stop_inside.mkdir(parents=True)
        stop_inside_result = invoke(guard, compact, external_runtime, stop_inside)
        require(stop_inside_result.returncode != 0 and
                "ARTIFACT_SCOPE_STOP_RECOVERY_OUTSIDE_UPLOAD=FAIL" in stop_inside_result.stdout and
                "ARTIFACT_SCOPE=FAIL" in stop_inside_result.stdout,
                "STOP recovery extracted sources/worktrees/binaries inside upload root are rejected",
                stop_inside_result.stdout + stop_inside_result.stderr)

        failure_evidence = base / "failure-evidence"
        failure_evidence.mkdir()
        (failure_evidence / "preflight-summary.txt").write_text(
            "HOST_PREFLIGHT=FAIL\nFAILED_COMMANDS=1\n", encoding="utf-8"
        )
        (failure_evidence / "failed-gate.stdout").write_text(
            "preserved failure stdout\n", encoding="utf-8"
        )
        (failure_evidence / "failed-gate.stderr").write_text(
            "preserved failure stderr\n", encoding="utf-8"
        )
        failure_result = invoke(guard, failure_evidence, external_runtime, external_stop_recovery)
        require(failure_result.returncode == 0 and
                "ARTIFACT_SCOPE=PASS" in failure_result.stdout and
                "ARTIFACT_SCOPE_FILE_COUNT=3" in failure_result.stdout,
                "compact failed-qualification evidence remains uploadable",
                failure_result.stdout + failure_result.stderr)

        guard_pos = workflow.find("id: evidence-scope")
        upload_pos = workflow.find("uses: actions/upload-artifact@v4")
        upload_step_pos = workflow.rfind("      - name:", 0, upload_pos)
        upload_block = workflow[upload_step_pos:] if upload_step_pos >= 0 else ""
        guard_block = workflow[guard_pos:upload_step_pos] if 0 <= guard_pos < upload_step_pos else ""
        require(0 <= guard_pos < upload_step_pos < upload_pos and
                "if: always()" in guard_block and
                "check-build68-artifact-scope.py" in guard_block and
                "build68-followup-preflight/build67-runtime-tests" in guard_block and
                '--stop-recovery-root "$GITHUB_WORKSPACE/build68-followup-preflight/stop-recovery-work"' in guard_block and
                "if: always() && steps.evidence-scope.outputs.upload_allowed == 'true'" in upload_block and
                "uses: actions/upload-artifact@v4" in upload_block and
                "path: build68-followup-logs/" in upload_block and
                "build68-followup-preflight/build67-runtime-tests" not in upload_block and
                "build68-followup-preflight/stop-recovery-work" not in upload_block,
                "workflow blocks upload on guard failure and keeps runtime and STOP scratch outside compact logs")

        require('ap.add_argument("--work-dir", type=Path, required=True' in stop_runner and
                'source_dir = work_dir / "sources"' in stop_runner and
                'worktrees = work_dir / "independent-worktrees"' in stop_runner and
                'bin_dir = work_dir / "bin"' in stop_runner and
                'rel.is_absolute() or ".." in rel.parts' in stop_runner and
                'member.isfile() or member.isdir()' in stop_runner and
                'tf.extractall(target, members=members)' in stop_runner,
                "STOP recovery extraction, worktrees and binaries use isolated scratch root without weakening TAR checks")
        require('"--work-dir", str(log_dir.parent / "build68-followup-preflight" / "stop-recovery-work")' in host_preflight,
                "host preflight routes STOP recovery scratch outside uploaded logs")

    print("ARTIFACT_SCOPE_REGRESSION=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
