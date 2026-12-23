#!/usr/bin/env python3
"""Capture illumos ld memory maps and exact invocations without changing link inputs."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess as sp
import sys
import time


def require(value: bool, message: str) -> None:
    if not value:
        raise RuntimeError(message)


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def output_arg(args: list[str]) -> str | None:
    for index, value in enumerate(args):
        if value == "-o" and index + 1 < len(args):
            return args[index + 1]
        if value.startswith("-o") and len(value) > 2:
            return value[2:]
    return None


def safe_name(path: str | None) -> str:
    if not path:
        return f"ld-aux-{time.time_ns()}"
    value = Path(path).as_posix().lstrip("/")
    value = re.sub(r"[^A-Za-z0-9_.-]+", "__", value)
    return value[:220]


def main() -> int:
    real = Path(os.environ["RUN012_REAL_LD"]).resolve(strict=True)
    map_dir = Path(os.environ["RUN012_LINK_MAP_DIR"]).resolve()
    log_path = Path(os.environ["RUN012_LINK_INVOCATIONS"])
    args = sys.argv[1:]
    require(args, "ld wrapper received no arguments")
    require("-m" not in args, "caller already supplied -m; refusing an ambiguous map mode")
    map_dir.mkdir(parents=True, exist_ok=True)
    out = output_arg(args)
    map_path = map_dir / (safe_name(out) + ".linkmap.txt")
    actual = [str(real), "-m", *args]
    with map_path.open("w", encoding="utf-8", errors="replace") as map_file:
        proc = sp.run(actual, stdout=map_file, stderr=sp.STDOUT, check=False)
    # Persist the invocation even on linker failure. A failed link may emit no
    # map at all; the nonzero status and empty-map hash are still evidence.
    require(map_path.is_file(), "link-editor map/log file was not created")
    row = {
        "argv": actual,
        "cwd": os.getcwd(),
        "output": out,
        "map": str(map_path),
        "map_sha256": sha(map_path),
        "map_size": map_path.stat().st_size,
        "returncode": proc.returncode,
    }
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as log:
        log.write(json.dumps(row, sort_keys=True) + "\n")
    if proc.returncode == 0 and map_path.stat().st_size == 0:
        print("ld_capture: successful link produced an empty -m map", file=sys.stderr)
        return 125
    return proc.returncode


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"ld_capture: {type(exc).__name__}: {exc}", file=sys.stderr)
        raise SystemExit(126)
