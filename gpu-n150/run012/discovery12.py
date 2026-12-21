#!/usr/bin/env python3
"""Exact-ID unittest discovery and execution for the current RUN012 contract."""
from __future__ import annotations

import argparse
import json
import sys
import unittest
from pathlib import Path
from typing import Iterable


MANIFEST_RELATIVE = Path("gpu-n150/evidence/run012/test-discovery-manifest.json")
GROUPS = ("run012", "actions", "replay_request", "seal_diagnostics")


def flatten(suite: unittest.TestSuite) -> list[unittest.TestCase]:
    result = []
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            result.extend(flatten(item))
        else:
            result.append(item)
    return result


def discover(root: Path, group: str, manifest: dict) -> int:
    if group not in GROUPS:
        raise ValueError("unknown discovery group: " + group)
    spec = manifest["groups"][group]
    start = (root / spec["directory"]).resolve()
    root = root.resolve()
    if start != root and root not in start.parents:
        raise ValueError("test discovery path escapes repository root")
    if not start.is_dir():
        raise FileNotFoundError("test discovery directory is missing: " + str(start))

    expected = spec["expected_ids"]
    if (type(expected) is not list or
            not all(type(item) is str and item for item in expected) or
            len(expected) != spec["expected_count"] or
            len(set(expected)) != len(expected)):
        raise ValueError("committed expected test ID manifest is malformed")

    loader = unittest.TestLoader()
    suite = loader.discover(
        start_dir=str(start),
        pattern=spec["pattern"],
        top_level_dir=str(start),
    )
    cases = flatten(suite)
    actual_ids = [case.id() for case in cases]
    duplicate_ids = sorted({item for item in actual_ids if actual_ids.count(item) > 1})
    actual_set, expected_set = set(actual_ids), set(expected)
    missing = sorted(expected_set - actual_set)
    unknown = sorted(actual_set - expected_set)

    if duplicate_ids or missing or unknown or len(actual_ids) != len(expected):
        report = {
            "group": group,
            "status": "FAIL",
            "expected_count": len(expected),
            "discovered_count": len(actual_ids),
            "duplicate_ids": duplicate_ids,
            "missing_ids": missing,
            "unknown_ids": unknown,
            "discovered_ids": sorted(actual_ids),
        }
        print("DISCOVERY_CONTRACT=" + json.dumps(report, sort_keys=True), flush=True)
        return 2

    runner = unittest.TextTestRunner(stream=sys.stdout, verbosity=2)
    result = runner.run(suite)
    successful = (
        result.wasSuccessful()
        and result.testsRun == len(expected)
        and len(result.skipped) == 0
        and len(result.expectedFailures) == 0
        and len(result.unexpectedSuccesses) == 0
        and len(result.failures) == 0
        and len(result.errors) == 0
    )
    report = {
        "group": group,
        "status": "PASS" if successful else "FAIL",
        "expected_count": len(expected),
        "discovered_count": len(actual_ids),
        "tests_run": result.testsRun,
        "skipped": len(result.skipped),
        "failures": len(result.failures),
        "errors": len(result.errors),
        "expected_failures": len(result.expectedFailures),
        "unexpected_successes": len(result.unexpectedSuccesses),
        "discovered_ids": sorted(actual_ids),
        "exit_code": 0 if successful else 1,
    }
    print("DISCOVERY_RESULT=" + json.dumps(report, sort_keys=True), flush=True)
    return 0 if successful else 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path,
                        default=Path(__file__).resolve().parents[2])
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--group", required=True, choices=GROUPS)
    args = parser.parse_args()
    root = args.root.resolve()
    manifest_path = args.manifest or (root / MANIFEST_RELATIVE)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("schema") != "oi-intel-n150-test-discovery-contract/v1":
        raise ValueError("unsupported test discovery manifest schema")
    return discover(root, args.group, manifest)


if __name__ == "__main__":
    raise SystemExit(main())
