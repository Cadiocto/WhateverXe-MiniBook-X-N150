#!/usr/bin/env python3
"""Deterministically derive history/RUN010-used.json from immutable RUN011/RUN010 evidence.

The output is DERIVED, never an assertion that the historical original was recovered.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import pathlib
import re
import stat
import zipfile
from pathlib import PurePosixPath

EXPECTED_R11_SHA = "6ff8f8bdfe3551fc8a279fbd7b627cd9a05429fa60324be83091051b939fe024"
EXPECTED_R10_SHA = "e820cefab40ab43511dbc82511cfe24d5d742268c708e4872b65d7b940c038d1"
EXPECTED_RUN = {
    "stage": "R10-K02",
    "id": 50477305481,
    "sha": "62979af4781ef7416d59694345f3d2d27968e8ae",
    "job": 155751484526,
    "attempt": 1,
}
EXPECTED_ARTIFACTS = {
    17305922164: (8215693, "cd3d78c1e28e93c18b1a0bfea2d2d5993e6e170f35f9bdff66e9e8ace4af8500", 374),
    17305662858: (3249, "373157ee99bc9701615ff1037bab8438b357bd35706c7d4b7fc4501fd0b64f8a", 7),
}


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def safe_member(name: str) -> None:
    if not name or "\\" in name:
        raise ValueError(f"unsafe ZIP member path: {name!r}")
    normalized = name[:-1] if name.endswith("/") else name
    path = PurePosixPath(normalized)
    if (path.is_absolute() or ".." in path.parts or not path.parts
            or path.as_posix() != normalized or normalized.startswith("/")):
        raise ValueError(f"unsafe ZIP member path: {name!r}")


def parse_sums(data: bytes) -> dict[str, str]:
    result = {}
    for line in data.decode("utf-8").splitlines():
        try:
            digest, name = line.split("  ", 1)
        except ValueError as exc:
            raise ValueError(f"malformed checksum row: {line!r}") from exc
        safe_member(name)
        if not re.fullmatch(r"[0-9a-f]{64}", digest) or name in result:
            raise ValueError(f"bad/duplicate checksum row: {name}")
        result[name] = digest
    return result


def verify_zip_bytes(blob: bytes, *, expected_sha: str | None = None,
                     expected_checks: int | None = None,
                     required_members: tuple[str, ...] = ()) -> tuple[dict, dict[str, bytes]]:
    actual_sha = sha_bytes(blob)
    if expected_sha and actual_sha != expected_sha:
        raise ValueError(f"outer ZIP SHA mismatch: {actual_sha} != {expected_sha}")
    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        infos = archive.infolist()
        names = [entry.filename for entry in infos]
        if len(names) != len(set(names)):
            raise ValueError("duplicate ZIP paths")
        for entry in infos:
            safe_member(entry.filename)
            mode = entry.external_attr >> 16
            if stat.S_ISLNK(mode):
                raise ValueError(f"ZIP symlink is not accepted: {entry.filename}")
        bad = archive.testzip()
        if bad is not None:
            raise ValueError(f"ZIP CRC failure: {bad}")
        if "SHA256SUMS.txt" not in names:
            raise ValueError("missing SHA256SUMS.txt")
        sums = parse_sums(archive.read("SHA256SUMS.txt"))
        files = {entry.filename for entry in infos if not entry.is_dir()}
        if files != set(sums) | {"SHA256SUMS.txt"}:
            raise ValueError("ZIP inventory does not equal checksum manifest")
        if expected_checks is not None and len(sums) != expected_checks:
            raise ValueError(f"internal checksum count {len(sums)} != {expected_checks}")
        for name, expected in sums.items():
            digest = hashlib.sha256()
            with archive.open(name, "r") as source:
                for chunk in iter(lambda: source.read(1024 * 1024), b""):
                    digest.update(chunk)
            if digest.hexdigest() != expected:
                raise ValueError(f"internal SHA mismatch: {name}")
        missing = set(required_members) - files
        if missing:
            raise ValueError(f"required ZIP members missing: {sorted(missing)}")
        selected = {name: archive.read(name) for name in required_members}
    return {
        "sha256": actual_sha,
        "size_in_bytes": len(blob),
        "zip_crc": "PASS",
        "internal_checks": len(sums),
    }, selected


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run011", type=pathlib.Path, required=True)
    parser.add_argument("--r10-k02-evidence", type=pathlib.Path, required=True)
    parser.add_argument("--r10-k02-outputs", type=pathlib.Path, required=True)
    parser.add_argument("--out", type=pathlib.Path, required=True)
    parser.add_argument("--provenance", type=pathlib.Path, required=True)
    parser.add_argument("--consumer-output", type=pathlib.Path)
    parser.add_argument("--consumer-expected", type=pathlib.Path)
    args = parser.parse_args()

    r11_result, r11_members = verify_zip_bytes(
        args.run011.read_bytes(), expected_sha=EXPECTED_R11_SHA,
        expected_checks=1000,
        required_members=("history/GPU-RUN010-TEAM-LEAD.zip",),
    )
    nested_r10 = r11_members["history/GPU-RUN010-TEAM-LEAD.zip"]
    r10_result, r10_members = verify_zip_bytes(
        nested_r10, expected_sha=EXPECTED_R10_SHA, expected_checks=698,
        required_members=("GIT-MANIFEST.json", "gpu-n150/evidence/run010/actions.json"),
    )
    manifest_bytes = r10_members["GIT-MANIFEST.json"]
    actions_bytes = r10_members["gpu-n150/evidence/run010/actions.json"]
    manifest = json.loads(manifest_bytes)
    actions_doc = json.loads(actions_bytes)
    if actions_doc.get("runs") != manifest.get("actions"):
        raise ValueError("R10 actions.json runs and GIT-MANIFEST actions differ")

    rows = [row for row in actions_doc["runs"] if row.get("stage") == "R10-K02"]
    if len(rows) != 1:
        raise ValueError("expected exactly one R10-K02 primary row")
    row = rows[0]
    for key, expected in EXPECTED_RUN.items():
        if row.get(key) != expected:
            raise ValueError(f"R10-K02 {key} mismatch: {row.get(key)!r} != {expected!r}")
    if row.get("status") != "completed" or row.get("conclusion") != "success":
        raise ValueError("R10-K02 was not a completed successful run")

    expected_ids = set(EXPECTED_ARTIFACTS)
    artifacts = row.get("artifacts")
    if not isinstance(artifacts, list):
        raise ValueError("R10-K02 artifact list missing")
    artifact_ids = [item.get("id") for item in artifacts]
    if len(artifact_ids) != len(set(artifact_ids)) or set(artifact_ids) != expected_ids:
        raise ValueError("R10-K02 artifact IDs are missing, duplicated or unexpected")

    artifact_results = []
    for artifact in artifacts:
        aid = artifact["id"]
        size, expected_sha, checks = EXPECTED_ARTIFACTS[aid]
        path = args.r10_k02_evidence if aid == 17305922164 else args.r10_k02_outputs
        result, selected = verify_zip_bytes(
            path.read_bytes(), expected_sha=expected_sha, expected_checks=checks,
            required_members=("manifest.json",),
        )
        if result["size_in_bytes"] != size or artifact.get("size_in_bytes") != size:
            raise ValueError(f"artifact {aid} size mismatch")
        if artifact.get("digest") != "sha256:" + expected_sha or artifact.get("n") != checks:
            raise ValueError(f"artifact {aid} metadata mismatch")
        artifact_manifest = json.loads(selected["manifest.json"])
        if aid == 17305922164:
            identity = (artifact_manifest.get("SHA"), artifact_manifest.get("RUN_ID"),
                        artifact_manifest.get("RUN_ATTEMPT"))
            wanted = (EXPECTED_RUN["sha"], str(EXPECTED_RUN["id"]), str(EXPECTED_RUN["attempt"]))
        else:
            identity = (artifact_manifest.get("sha"), artifact_manifest.get("run"))
            wanted = (EXPECTED_RUN["sha"], str(EXPECTED_RUN["id"]))
        if identity != wanted:
            raise ValueError(f"artifact {aid} manifest identity mismatch")
        artifact_results.append({
            "artifact_id": aid, "file": path.name, "size_in_bytes": size,
            "sha256": expected_sha, "zip_crc": "PASS",
            "expected_internal_checks": checks, "internal_checks": result["internal_checks"],
            "manifest_binding": "PASS",
        })

    derived = [row]
    output_bytes = (json.dumps(derived, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    consumer = {"status": "NOT RUN"}
    if args.consumer_output or args.consumer_expected:
        if not (args.consumer_output and args.consumer_expected):
            raise ValueError("pass both --consumer-output and --consumer-expected")
        actual = args.consumer_output.read_bytes()
        expected = args.consumer_expected.read_bytes()
        if actual != expected:
            raise ValueError("consumer12.py output does not byte-match consumer-before.json")
        consumer = {
            "status": "PASS", "output_bytes": len(actual),
            "output_sha256": sha_bytes(actual), "matches": args.consumer_expected.name,
        }

    provenance = {
        "schema": "oi-intel-n150-derived-run010-used-provenance/v1",
        "classification": "DERIVED — NOT AN ORIGINAL HISTORICAL FILE",
        "target_file": "history/RUN010-used.json",
        "generation_rule": "Select exactly the R10-K02 row from the verified RUN010 Actions inventory because RUN012 verify12.py reuses only this stage's original evidence and outputs.",
        "run": {
            "stage": row["stage"], "run_id": row["id"], "run_attempt": row["attempt"],
            "job_id": row["job"], "source_sha": row["sha"], "conclusion": row["conclusion"],
        },
        "primary_sources": [
            {
                "archive": args.run011.name, "sha256": r11_result["sha256"],
                "size_in_bytes": r11_result["size_in_bytes"],
                "internal_checks": r11_result["internal_checks"],
                "member": "history/GPU-RUN010-TEAM-LEAD.zip",
                "nested_sha256": r10_result["sha256"],
                "nested_size_in_bytes": r10_result["size_in_bytes"],
                "nested_internal_checks": r10_result["internal_checks"],
            },
            {"member": "GIT-MANIFEST.json", "sha256": sha_bytes(manifest_bytes),
             "size_in_bytes": len(manifest_bytes)},
            {"member": "gpu-n150/evidence/run010/actions.json", "sha256": sha_bytes(actions_bytes),
             "size_in_bytes": len(actions_bytes)},
        ],
        "cross_source_consistency": "PASS — actions.json runs equals GIT-MANIFEST actions; R10-K02 identity and row match.",
        "consumer_reproduction": consumer,
        "artifacts": sorted(artifact_results, key=lambda item: item["artifact_id"]),
        "derived_file": {"sha256": sha_bytes(output_bytes), "size_in_bytes": len(output_bytes)},
        "limitations": [
            "This is not represented as the historical original RUN010-used.json.",
            "RUN012 full verify12.py acceptance must be established separately.",
        ],
    }
    provenance_bytes = (json.dumps(provenance, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.provenance.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(output_bytes)
    args.provenance.write_bytes(provenance_bytes)
    print(json.dumps({
        "derived": str(args.out), "sha256": sha_bytes(output_bytes),
        "provenance": str(args.provenance), "provenance_sha256": sha_bytes(provenance_bytes),
        "r11": r11_result, "r10": r10_result, "artifacts": artifact_results,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
