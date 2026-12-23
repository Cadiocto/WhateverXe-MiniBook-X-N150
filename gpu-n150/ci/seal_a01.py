#!/usr/bin/env python3
"""Seal RUN012 A0/A1 evidence without upgrading partial results to PASS."""
from __future__ import annotations

import datetime
import hashlib
import json
import os
from pathlib import Path

E = Path("evidence")
O = Path("outputs")


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def seal(folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    rows = []
    for path in sorted(folder.rglob("*")):
        if path.is_symlink():
            raise RuntimeError("symlink in evidence archive: " + str(path))
        if path.is_file() and path.name != "SHA256SUMS.txt":
            rows.append(f"{sha(path)}  {path.relative_to(folder).as_posix()}\n")
    (folder / "SHA256SUMS.txt").write_text("".join(rows), encoding="utf-8")


def read_json(path: Path) -> dict:
    if not path.is_file() or path.is_symlink():
        return {}
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}


def main() -> None:
    E.mkdir(exist_ok=True)
    outcomes = {name.lower(): os.environ.get(name + "_OUTCOME", "unknown")
                for name in ("KVM", "PREPARE", "VM", "VERIFY_KVM", "INSPECT")}
    guest_exit = (E / "guest-a01.exit").read_text().strip().split("\t") if (E / "guest-a01.exit").is_file() else []
    collect_exit = (E / "collect-a01.exit").read_text().strip() if (E / "collect-a01.exit").is_file() else "MISSING"
    acceptance = read_json(E / "a01-static-review/acceptance.json")
    statuses = {
        "kvm_preflight": outcomes["kvm"],
        "prepare": outcomes["prepare"],
        "vm": outcomes["vm"],
        "actual_vm_kvm_verification": outcomes["verify_kvm"],
        "host_static_inspection": outcomes["inspect"],
        "guest_exit": guest_exit,
        "collection_exit": collect_exit,
        "acceptance": acceptance.get("result", "NOT RUN"),
    }
    passed = (all(outcomes[k] == "success" for k in outcomes)
              and guest_exit[:2] == ["guest-a01-complete", "0"]
              and collect_exit == "0"
              and acceptance.get("result") == "PASS")
    status = {
        "schema": "OI-N150-GPU-RUN012-A01-STATUS-1",
        "result": "PASS" if passed else "FAIL_OR_INCOMPLETE",
        "scope": "A0/A1 isolated native compile and link only",
        "repository": os.environ.get("GITHUB_REPOSITORY"),
        "ref": os.environ.get("GITHUB_REF"),
        "commit": os.environ.get("GITHUB_SHA"),
        "run_id": os.environ.get("GITHUB_RUN_ID"),
        "run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
        "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "outcomes": statuses,
        "driver_load": "NOT AUTHORIZED / NOT RUN",
        "probe_attach": "NOT AUTHORIZED / NOT RUN",
        "gpu_hardware": "NOT PASSTHROUGH / NOT TESTED",
        "runtime_abi": "UNVERIFIED",
        "display": "NOT TESTED",
        "mesa_vaapi": "NOT TESTED",
    }
    (E / "status.json").write_text(json.dumps(status, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    (E / "STATUS.txt").write_text(status["result"] + "\n", encoding="utf-8")
    if O.is_dir():
        (O / "status.json").write_text(json.dumps(status, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        seal(O)
    seal(E)
    print(json.dumps(status, sort_keys=True, indent=2), flush=True)
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
