#!/usr/bin/env python3
"""Fail-closed contract for the candidate-only Build68 production workflow."""
from __future__ import annotations
import argparse
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workflow", type=Path, required=True)
    args = ap.parse_args()
    text = args.workflow.read_text(encoding="utf-8")
    checks = [
        ("build68-workflow-name", "name: CHUWI Build68 candidate OpenIndiana production build" in text),
        ("candidate-only-workflow-file-push-and-manual-dispatch",
         "push:" in text and "workflow_dispatch:" in text and
         "branches:" in text and
         "- agent/build67-p31-lpss-buildfix-20261215" in text and
         '      - ".github/workflows/build68-candidate-production.yml"' in text and
         text.index("push:") < text.index("workflow_dispatch:") and
         text.index("paths:") > text.index("push:") and
         text.index("paths:") < text.index("workflow_dispatch:")),
        ("no-pull-request-trigger", "pull_request:" not in text),
        ("workflow-id-identity", "WORKFLOW_ID=BUILD68-CANDIDATE-OPENINDIANA" in text),
        ("requires-31-patch-series", "PATCH_SERIES_REQUIRED=31" in text),
        ("p1-p31-host-preflight", "Full exact-target P1-P31 host qualification" in text and "run-build68-host-preflight.py" in text),
        ("candidate-branch-only", "ref: agent/build67-p31-lpss-buildfix-20261215" in text),
        ("production-base-pinned", "PRODUCTION_HEAD=1dc64d534b37529b07f81c4bc7e02a2ff78bc191" in text and "PRODUCTION_TREE=340ed7c0b427630b6b5b660bebf83b310f6a5d28" in text),
        ("production-branch-not-mutated", "PRODUCTION_BRANCH_MUTATION=NONE" in text),
        ("ubuntu-24.04-host", "runs-on: ubuntu-24.04" in text),
        ("openindiana-vm-v1", "uses: vmactions/openindiana-vm@v1" in text),
        ("openindiana-202610-build", 'release: "202610-build"' in text),
        ("x86_64-target", "arch: x86_64" in text),
        ("no-cancel-in-progress", "cancel-in-progress: false" in text),
        ("host-source-archive-before-vm", "illumos-gate-production.tar" in text and text.index("illumos-gate-production.tar") < text.index("uses: vmactions/openindiana-vm@v1")),
        ("guest-source-localization-step", "Package exact replayed illumos source for guest-local build" in text),
        ("guest-harvest-reads-shared-vm-output", 'OUT="$GITHUB_WORKSPACE/touchpad-production-logs/guest-harvest"' in text and "touchpad-production-preflight/illumos-gate/log" not in text),
        ("artifact-always-upload", "if: always()" in text and "actions/upload-artifact@v4" in text),
        ("no-continue-on-error", "continue-on-error:" not in text),
        ("no-hidden-true-fallback", "|| true" not in text),
    ]
    failed = 0
    for name, ok in checks:
        print(f"{'PASS' if ok else 'FAIL'} {name}")
        failed += not ok
    print(f"BUILD68_WORKFLOW_CONTRACT={'PASS' if failed == 0 else 'FAIL'}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
