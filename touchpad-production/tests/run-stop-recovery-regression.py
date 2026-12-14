#!/usr/bin/env python3
"""Run PATCH28 STOP/recovery C and source-contract tests against exact replayed source."""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import tarfile

EXPECTED_ARCHIVE_SHA256 = "d7c27e4bbaecc329908220b443069d656a2dbbdd2063ab54d656f1cb446d22a6"
KERNEL_REL = Path("usr/src/uts/intel/intel_lpss_i2c")
PATCH_REL = Path("patches/0028-designware-stop-recovery-and-post-error-transaction.patch")


def save(base: Path, suffix: str, value: str) -> None:
    base.with_suffix(suffix).write_text(value, encoding="utf-8")


def run_logged(label: str, command: list[str], cwd: Path, log_dir: Path) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(command, cwd=cwd, text=True, capture_output=True, check=False)
    base = log_dir / label
    save(base, ".stdout", result.stdout)
    save(base, ".stderr", result.stderr)
    save(base, ".exit-code", f"{result.returncode}\n")
    print(f"{label.upper()}_EXIT={result.returncode}")
    if result.stdout:
        print(result.stdout, end="" if result.stdout.endswith("\n") else "\n")
    if result.stderr:
        print(result.stderr, file=sys.stderr, end="" if result.stderr.endswith("\n") else "\n")
    return result


def safe_extract(archive: Path, target: Path) -> None:
    with tarfile.open(archive, "r:gz") as tf:
        members = tf.getmembers()
        for member in members:
            rel = PurePosixPath(member.name)
            if rel.is_absolute() or ".." in rel.parts or not (member.isfile() or member.isdir()):
                raise SystemExit(f"unsafe STOP test archive member: {member.name}")
        tf.extractall(target, members=members)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--kernel-root", type=Path, required=True)
    ap.add_argument("--production-root", type=Path, required=True)
    ap.add_argument("--log-dir", type=Path, required=True)
    ap.add_argument("--cc", default="cc")
    args = ap.parse_args()

    kernel_root = args.kernel_root.resolve()
    production = args.production_root.resolve()
    log_dir = args.log_dir.resolve()
    log_dir.mkdir(parents=True, exist_ok=True)
    archive = production / "tests/stop-recovery-tests.tar.gz"
    actual = hashlib.sha256(archive.read_bytes()).hexdigest()
    if actual != EXPECTED_ARCHIVE_SHA256:
        raise SystemExit(f"STOP_TEST_ARCHIVE_SHA256_MISMATCH expected={EXPECTED_ARCHIVE_SHA256} actual={actual}")
    save(log_dir / "test-archive", ".sha256", actual + "\n")

    source_dir = log_dir / "sources"
    source_dir.mkdir(parents=True, exist_ok=True)
    safe_extract(archive, source_dir)
    dw_dir = kernel_root / KERNEL_REL
    required = ("dw-stop-recovery-harness.c", "test-stop-recovery-source-contract.py",
                "stop-prepatch-negative-control.c")
    for name in required:
        if not (source_dir / name).is_file():
            raise SystemExit(f"STOP regression source missing: {name}")

    binary = log_dir / "dw-stop-recovery-harness"
    compile_cmd = [
        args.cc, "-std=c99", "-Wall", "-Wextra", "-Werror", "-pedantic",
        "-I", str(dw_dir), str(source_dir / "dw-stop-recovery-harness.c"),
        str(dw_dir / "dw_i2c_plan.c"), str(dw_dir / "dw_i2c_exec.c"),
        str(dw_dir / "dw_i2c_retarget.c"), "-o", str(binary),
    ]
    compiled = run_logged("stop-harness-compile", compile_cmd, production, log_dir)
    if compiled.returncode != 0:
        return compiled.returncode
    ran = run_logged("stop-harness", [str(binary)], production, log_dir)
    if ran.returncode != 0 or "ASSERTIONS=21" not in ran.stdout or "EXIT=0" not in ran.stdout:
        return ran.returncode or 1

    source_contract = run_logged(
        "stop-source-contract",
        [sys.executable, str(source_dir / "test-stop-recovery-source-contract.py"),
         "--kernel-root", str(kernel_root), "--production-root", str(production)],
        production, log_dir,
    )
    if (source_contract.returncode != 0 or "ASSERTIONS=11" not in source_contract.stdout
            or "EXIT=0" not in source_contract.stdout):
        return source_contract.returncode or 1

    # Reconstruct a P27-only source fragment by reversing only the authentic
    # PATCH28 files in a disposable tree. This proves the stale-STOP negative
    # control still fails on the pre-fix executor without a stub implementation.
    prepatch_root = log_dir / "p27-only"
    for rel in (
        KERNEL_REL / "dw_i2c_exec.c",
        KERNEL_REL / "dw_i2c_exec.h",
        KERNEL_REL / "dw_i2c_plan.c",
        KERNEL_REL / "dw_i2c_plan.h",
        KERNEL_REL / "dw_i2c_retarget.c",
        KERNEL_REL / "dw_i2c_retarget.h",
        KERNEL_REL / "intel_lpss_i2c.c",
    ):
        destination = prepatch_root / rel
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(kernel_root / rel, destination)
    patch = production / PATCH_REL
    reverse_check = run_logged("p27-reverse-check", ["git", "apply", "--reverse", "--check", str(patch)],
                               prepatch_root, log_dir)
    if reverse_check.returncode != 0:
        return reverse_check.returncode
    reverse = run_logged("p27-reverse-apply", ["git", "apply", "--reverse", str(patch)],
                         prepatch_root, log_dir)
    if reverse.returncode != 0:
        return reverse.returncode
    prepatch_dw = prepatch_root / KERNEL_REL
    negative_binary = log_dir / "stop-prepatch-negative-control"
    negative_compile = run_logged(
        "prepatch-negative-compile",
        [args.cc, "-std=c99", "-Wall", "-Wextra", "-Werror", "-pedantic",
         "-I", str(prepatch_dw), str(source_dir / "stop-prepatch-negative-control.c"),
         str(prepatch_dw / "dw_i2c_exec.c"), str(prepatch_dw / "dw_i2c_plan.c"),
         "-o", str(negative_binary)],
        production, log_dir,
    )
    if negative_compile.returncode != 0:
        return negative_compile.returncode
    negative = run_logged("prepatch-negative-control", [str(negative_binary)], production, log_dir)
    expected_negative = "EXPECTED_NEGATIVE_CONTROL: pre-P28 executor returned SUCCESS with stale STOP_DET and TXFLR=4"
    if negative.returncode != 0 or expected_negative not in negative.stdout:
        return negative.returncode or 1

    print("STOP_RECOVERY_REGRESSION=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
