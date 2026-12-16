#!/usr/bin/env python3
"""Fail-closed contract for the isolated P1-P32 follow-up qualification."""
from __future__ import annotations
import argparse
from pathlib import Path

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workflow", type=Path, required=True)
    args = ap.parse_args()
    text = args.workflow.read_text(encoding="utf-8")
    checks = [
        ("followup-branch-only", "- agent/build68-followup-log-shutdown-input-20261215" in text and "ref: agent/build68-followup-log-shutdown-input-20261215" in text),
        ("host-qualification-only", "run-build68-host-preflight.py" in text and "vmactions/openindiana-vm" not in text and "production-build" not in text.lower()),
        ("p1-p32-contract", "PATCH_SERIES_COUNT=32" in text and "P1-P32 host qualification" in text),
        ("pinned-kernel-commit", "c893fd03ad8b8be59f62b9f3a1573835ff5b1b67" in text),
        ("pinned-kernel-tree", "9d4100ed5e07833d4ccabb21341749c11dbfb6ee" in text),
        ("one-test-job", text.count("\n  qualify:") == 1 and text.count("\n    steps:") == 1),
        ("non-cancelling-concurrency", "cancel-in-progress: false" in text),
        ("artifact-scope-guard-before-upload",
         "id: evidence-scope" in text and
         "if: always() && steps.evidence-scope.outputs.upload_allowed == 'true'" in text and
         "check-build68-artifact-scope.py" in text and
         "build68-followup-preflight/build67-runtime-tests" in text and
         text.index("id: evidence-scope") < text.index("uses: actions/upload-artifact@v4")),
        ("host-test-command-count-is-current", "TEST_COMMANDS=42" in text),
        ("always-upload-evidence", "if: always()" in text and "actions/upload-artifact@v4" in text),
        ("no-manual-dispatch-or-production-job", "workflow_dispatch:" not in text and "production:" not in text),
    ]
    failed = 0
    for name, ok in checks:
        print(f"{'PASS' if ok else 'FAIL'} {name}")
        failed += not ok
    print(f"FOLLOWUP_WORKFLOW_CONTRACT={'PASS' if failed == 0 else 'FAIL'}")
    return 0 if failed == 0 else 1

if __name__ == "__main__":
    raise SystemExit(main())
