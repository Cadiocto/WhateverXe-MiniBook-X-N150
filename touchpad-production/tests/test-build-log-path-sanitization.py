#!/usr/bin/env python3
"""Regression-test Actions-safe nightly log paths and collision handling."""
from __future__ import annotations
import csv
from pathlib import Path
import subprocess
import sys
import tempfile

def main() -> int:
    root = Path(sys.argv[1]).resolve()
    helper = root / "build/normalize-build-logs.py"
    with tempfile.TemporaryDirectory(prefix="chuwi-log-paths-") as temp_name:
        temp = Path(temp_name)
        source = temp / "source" / "nightly-artifacts"
        listing = temp / "file-list.txt"
        output = temp / "artifact"
        mapping = temp / "path-map.csv"
        (source / "log.2026-12-13.09:14").mkdir(parents=True)
        (source / "log.2026-12-13.09:14" / "mail_msg").write_text("mail diagnostic\n", encoding="utf-8")
        (source / "odd<name>|part?.txt").write_text("second diagnostic\n", encoding="utf-8")
        (source / "collision").mkdir()
        (source / "collision" / "same:name").write_text("first\n", encoding="utf-8")
        (source / "collision" / "same?name").write_text("second\n", encoding="utf-8")
        listed = sorted(p for p in source.rglob("*") if p.is_file())
        listing.write_text("".join(str(p) + "\n" for p in listed), encoding="utf-8")
        result = subprocess.run(
            [sys.executable, str(helper), str(source), str(listing), str(output), str(mapping)],
            text=True, capture_output=True, check=False,
        )
        if result.returncode:
            print(result.stdout)
            print(result.stderr, file=sys.stderr)
            return 1
        paths = sorted(p.relative_to(output).as_posix() for p in output.rglob("*") if p.is_file())
        if "log.2026-12-13.09_14/mail_msg" not in paths:
            raise SystemExit("colon-containing time path was not normalized")
        if "odd_name__part_.txt" not in paths:
            raise SystemExit(f"invalid characters were not normalized: {paths}")
        collisions = [p for p in paths if p.startswith("collision/")]
        if len(collisions) != 2 or len(set(collisions)) != 2:
            raise SystemExit(f"sanitized filename collision was not resolved: {paths}")
        for path in paths:
            for component in path.split("/"):
                if any(ch in component for ch in '<>:"\\|?*'):
                    raise SystemExit(f"unsafe artifact component remains: {path}")
            if not (output / path).is_file():
                raise SystemExit(f"copied file missing: {path}")
        with mapping.open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        if not any("09:14/mail_msg" in row["original_relative_path"] for row in rows):
            raise SystemExit("path mapping lost original colon-containing name")
        if len(rows) != 4:
            raise SystemExit(f"expected four audit mappings, got {len(rows)}")
    print("BUILD_LOG_PATH_SANITIZATION=PASS")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
