#!/usr/bin/env python3
"""Copy nightly logs with Windows/Actions-safe path components and an audit map."""
from __future__ import annotations
import csv
import os
from pathlib import Path
import re
import shutil
import sys

INVALID = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
RESERVED = re.compile(r"^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?$", re.I)

def safe_component(component: str) -> str:
    value = INVALID.sub("_", component).rstrip(" .")
    if not value:
        value = "_"
    if RESERVED.match(value):
        value = "_" + value
    return value

def unique_relative(relative: Path, used: set[str]) -> Path:
    candidate = Path(*(safe_component(part) for part in relative.parts))
    key = candidate.as_posix().casefold()
    if key not in used:
        used.add(key)
        return candidate
    parent = candidate.parent
    stem, suffix = os.path.splitext(candidate.name)
    index = 1
    while True:
        candidate = parent / f"{stem}__{index}{suffix}"
        key = candidate.as_posix().casefold()
        if key not in used:
            used.add(key)
            return candidate
        index += 1

def main() -> int:
    if len(sys.argv) != 5:
        raise SystemExit("usage: normalize-build-logs.py SOURCE_ROOT FILE_LIST DESTINATION MAPPING_CSV")
    source_root = Path(sys.argv[1]).resolve()
    file_list = Path(sys.argv[2])
    destination = Path(sys.argv[3])
    mapping_path = Path(sys.argv[4])
    destination.mkdir(parents=True, exist_ok=True)
    mapping_path.parent.mkdir(parents=True, exist_ok=True)
    used: set[str] = set()
    rows: list[tuple[str, str]] = []
    copied = 0
    renamed = 0
    for raw in file_list.read_text(encoding="utf-8", errors="surrogateescape").splitlines():
        if not raw:
            continue
        listed = Path(raw)
        source = (listed if listed.is_absolute() else source_root / listed).resolve(strict=True)
        try:
            relative = source.relative_to(source_root)
        except ValueError as exc:
            raise SystemExit(f"refusing log outside source tree: {source}") from exc
        if not source.is_file():
            continue
        safe_relative = unique_relative(relative, used)
        target = destination / safe_relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        rows.append((relative.as_posix(), safe_relative.as_posix()))
        copied += 1
        renamed += relative.as_posix() != safe_relative.as_posix()
    with mapping_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("original_relative_path", "artifact_relative_path"))
        writer.writerows(rows)
    print(f"BUILD_LOG_PATH_SANITIZATION=PASS files={copied} renamed={renamed}")
    print(f"BUILD_LOG_PATH_MAPPING={mapping_path}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
