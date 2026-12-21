#!/usr/bin/env python3
"""Host regressions: inspection failures must still produce a sealed FAIL record."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SEAL = Path(__file__).resolve().parent / "seal.py"
REQUEST = Path(__file__).resolve().parent / "request.json"


class SealInspection(unittest.TestCase):
    def execute(self, payload=None):
        with tempfile.TemporaryDirectory(prefix="seal-inspection-") as directory:
            root = Path(directory)
            evidence = root / "evidence"
            evidence.mkdir()
            if payload is not None:
                (evidence / "inspection.json").write_bytes(payload)
            env = dict(os.environ)
            result = subprocess.run(
                [sys.executable, "-B", str(SEAL)],
                cwd=root,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                check=False,
            )
            self.assertEqual(result.returncode, 1, result.stdout.decode("utf-8", "replace"))
            for name in ("inspection-error.json", "status.json", "STATUS.txt",
                         "manifest.json", "SHA256SUMS.txt"):
                self.assertTrue((evidence / name).is_file(), name + " was not sealed")
            status = json.loads((evidence / "status.json").read_text(encoding="utf-8"))
            diagnostic = json.loads((evidence / "inspection-error.json").read_text(encoding="utf-8"))
            manifest = json.loads((evidence / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(status["execution"], "FAIL")
            self.assertEqual(status["inspection"]["status"], "FAIL")
            self.assertEqual(status["inspection"]["diagnostic_file"], "inspection-error.json")
            self.assertIn("inspection-error.json", manifest["files"])
            self.assertEqual(diagnostic["file"], "inspection.json")
            return diagnostic

    def test_missing_inspection_is_saved_as_failure(self):
        diagnostic = self.execute()
        self.assertEqual(diagnostic["code"], "INSPECTION_MISSING")

    def test_truncated_inspection_is_saved_as_failure(self):
        diagnostic = self.execute(b'{"truncated":')
        self.assertEqual(diagnostic["code"], "INSPECTION_JSON_INVALID")
        self.assertEqual(diagnostic["byte_size"], len(b'{"truncated":'))
        self.assertRegex(diagnostic["sha256"], r"^[0-9a-f]{64}$")

    def test_non_object_inspection_is_saved_as_failure(self):
        diagnostic = self.execute(b"[]")
        self.assertEqual(diagnostic["code"], "INSPECTION_NOT_OBJECT")


if __name__ == "__main__":
    unittest.main()
