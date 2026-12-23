#!/usr/bin/env python3
"""Fail-closed unit tests for RUN012 A0/A1 evidence sealing."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CI = Path(__file__).resolve().parent
SEAL = CI / "seal_a01.py"


class SealTests(unittest.TestCase):
    def execute_seal(self, *, acceptance: dict | None) -> tuple[subprocess.CompletedProcess, dict]:
        with tempfile.TemporaryDirectory(prefix="run012-seal-test-") as tmp:
            root = Path(tmp)
            evidence = root / "evidence"
            review = evidence / "a01-static-review"
            review.mkdir(parents=True)
            if acceptance is not None:
                (review / "acceptance.json").write_text(
                    json.dumps(acceptance) + "\n", encoding="utf-8")
            (evidence / "guest-a01.exit").write_text(
                "guest-a01-complete\t0\n", encoding="utf-8")
            (evidence / "collect-a01.exit").write_text("0\n", encoding="utf-8")
            env = dict(os.environ)
            for name in ("KVM", "PREPARE", "VM", "VERIFY_KVM", "INSPECT"):
                env[name + "_OUTCOME"] = "success"
            env.update({
                "GITHUB_REPOSITORY": "Cadiocto/WhateverXe-MiniBook-X-N150",
                "GITHUB_REF": "refs/heads/agent/oi-intel-n150-gpu",
                "GITHUB_SHA": "0123456789abcdef0123456789abcdef01234567",
                "GITHUB_RUN_ID": "1",
                "GITHUB_RUN_ATTEMPT": "1",
            })
            result = subprocess.run(
                [sys.executable, str(SEAL)], cwd=root, env=env,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=False)
            status = json.loads((evidence / "status.json").read_text(encoding="utf-8"))
            return result, status

    def test_missing_inspection_acceptance_cannot_be_sealed_as_pass(self):
        result, status = self.execute_seal(acceptance=None)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertEqual(status["result"], "FAIL_OR_INCOMPLETE")
        self.assertEqual(status["outcomes"]["acceptance"], "NOT RUN")

    def test_explicit_complete_gate_results_are_required_for_pass(self):
        result, status = self.execute_seal(acceptance={"result": "PASS"})
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(status["result"], "PASS")
        self.assertEqual(status["scope"], "A0/A1 isolated native compile and link only")


if __name__ == "__main__":
    unittest.main(verbosity=2)
