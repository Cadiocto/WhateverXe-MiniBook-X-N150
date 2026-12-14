#!/usr/bin/env python3
"""Fail-closed contract for the single OpenIndiana production workflow."""
from __future__ import annotations
import argparse
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workflow", type=Path, required=True)
    args = ap.parse_args()
    text = args.workflow.read_text(encoding="utf-8")
    checks = [
        ("workflow-id-identity", "WORKFLOW_ID=444050016" in text),
        ("requires-28-patch-series", "PATCH_SERIES_REQUIRED=28" in text),
        ("28-patch-host-preflight", "complete 28-patch host preflight" in text),
        ("branch-is-touchpad-standalone", "branches: [touchpad-standalone]" in text),
        ("ubuntu-24.04-host", "runs-on: ubuntu-24.04" in text),
        ("openindiana-vm-v1", "uses: vmactions/openindiana-vm@v1" in text),
        ("openindiana-202610-build", 'release: "202610-build"' in text),
        ("x86_64-target", "arch: x86_64" in text),
        ("no-cancel-in-progress", "cancel-in-progress: false" in text),
        ("complete-host-preflight-runner", "tests/run-host-preflight.py" in text),
        ("host-source-archive-before-vm", "illumos-gate-production.tar" in text and text.index("illumos-gate-production.tar") < text.index("uses: vmactions/openindiana-vm@v1")),
        ("guest-source-localization-step", "Package exact replayed source for guest-local build" in text),
        ("guest-harvest-reads-shared-vm-output", 'OUT="$GITHUB_WORKSPACE/touchpad-production-logs/guest-harvest"' in text and "touchpad-production-preflight/illumos-gate/log" not in text),
        ("artifact-always-upload", "if: always()" in text and "actions/upload-artifact@v4" in text),
        ("no-continue-on-error", "continue-on-error:" not in text),
        ("no-hidden-true-fallback", "|| true" not in text),
    ]
    failed = 0
    for name, ok in checks:
        print(f"{'PASS' if ok else 'FAIL'} {name}")
        failed += not ok
    print(f"PRODUCTION_WORKFLOW_CONTRACT={'PASS' if failed == 0 else 'FAIL'}")
    return 0 if failed == 0 else 1

if __name__ == "__main__":
    raise SystemExit(main())
