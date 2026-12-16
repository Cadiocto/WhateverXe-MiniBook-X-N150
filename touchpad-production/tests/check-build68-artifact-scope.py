#!/usr/bin/env python3
"""Fail-closed deterministic scope guard for uploaded Build68 evidence."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import stat
import sys

MAX_FILES = 1000
MAX_BYTES = 25 * 1024 * 1024


def _inside(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def measure(root: Path) -> tuple[int, int, list[str]]:
    count = 0
    total_bytes = 0
    errors: list[str] = []
    try:
        root_info = root.lstat()
    except OSError as exc:
        return count, total_bytes, [f"upload root unavailable: {exc}"]
    if not stat.S_ISDIR(root_info.st_mode) or stat.S_ISLNK(root_info.st_mode):
        return count, total_bytes, ["upload root is not a real directory"]

    def walk_error(exc: OSError) -> None:
        errors.append(f"directory traversal failed: {exc}")

    for current, dirnames, filenames in os.walk(
        root, topdown=True, followlinks=False, onerror=walk_error
    ):
        dirnames.sort()
        filenames.sort()
        retained_dirs: list[str] = []
        for name in dirnames:
            path = Path(current) / name
            try:
                mode = path.lstat().st_mode
            except OSError as exc:
                errors.append(f"cannot inspect directory entry {path}: {exc}")
                continue
            if stat.S_ISDIR(mode) and not stat.S_ISLNK(mode):
                retained_dirs.append(name)
            else:
                errors.append(f"unsupported directory entry: {path}")
        dirnames[:] = retained_dirs

        for name in filenames:
            path = Path(current) / name
            try:
                info = path.lstat()
            except OSError as exc:
                errors.append(f"cannot inspect file entry {path}: {exc}")
                continue
            if stat.S_ISREG(info.st_mode):
                count += 1
                total_bytes += info.st_size
            else:
                errors.append(f"unsupported non-regular upload entry: {path}")
    return count, total_bytes, errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--upload-root", type=Path, required=True)
    parser.add_argument("--runtime-root", type=Path, required=True)
    parser.add_argument("--stop-recovery-root", type=Path, required=True)
    args = parser.parse_args()

    # Keep the upload root lexical so lstat rejects a symlink at the root.
    # Resolve both roots separately for a second, physical containment check.
    upload_root = Path(os.path.abspath(args.upload_root))
    runtime_root = Path(os.path.abspath(args.runtime_root))
    stop_recovery_root = Path(os.path.abspath(args.stop_recovery_root))
    upload_real = Path(os.path.realpath(upload_root))
    runtime_real = Path(os.path.realpath(runtime_root))
    stop_recovery_real = Path(os.path.realpath(stop_recovery_root))
    runtime_inside = (
        _inside(runtime_root, upload_root) or
        _inside(runtime_real, upload_real)
    )
    stop_recovery_inside = (
        _inside(stop_recovery_root, upload_root) or
        _inside(stop_recovery_real, upload_real)
    )
    file_count, total_bytes, errors = measure(upload_root)

    print("ARTIFACT_SCOPE_UPLOAD_ROOT=" + str(upload_root))
    print("ARTIFACT_SCOPE_RUNTIME_ROOT=" + str(runtime_root))
    print("ARTIFACT_SCOPE_FILE_COUNT=" + str(file_count))
    print("ARTIFACT_SCOPE_TOTAL_BYTES=" + str(total_bytes))
    print("ARTIFACT_SCOPE_LIMIT_FILES=" + str(MAX_FILES))
    print("ARTIFACT_SCOPE_LIMIT_BYTES=" + str(MAX_BYTES))
    print("ARTIFACT_SCOPE_RUNTIME_OUTSIDE_UPLOAD=" + ("FAIL" if runtime_inside else "PASS"))
    print("ARTIFACT_SCOPE_STOP_RECOVERY_OUTSIDE_UPLOAD=" + ("FAIL" if stop_recovery_inside else "PASS"))

    if runtime_inside:
        errors.append("expanded runtime tests are inside the upload directory")
    if stop_recovery_inside:
        errors.append("STOP recovery extracted sources/worktrees/binaries are inside the upload directory")
    if file_count > MAX_FILES:
        errors.append(f"regular-file count {file_count} exceeds {MAX_FILES}")
    if total_bytes > MAX_BYTES:
        errors.append(f"aggregate bytes {total_bytes} exceeds {MAX_BYTES}")
    for error in errors:
        print("ARTIFACT_SCOPE_ERROR=" + error, file=sys.stderr)

    if errors:
        print("ARTIFACT_SCOPE=FAIL")
        return 1

    output_path = os.environ.get("GITHUB_OUTPUT")
    if output_path:
        with open(output_path, "a", encoding="utf-8") as output:
            output.write("upload_allowed=true\n")
    print("ARTIFACT_SCOPE=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
