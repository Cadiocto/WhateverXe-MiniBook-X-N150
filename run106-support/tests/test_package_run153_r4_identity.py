#!/usr/bin/env python3
from __future__ import annotations

import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKAGE_PATH = ROOT / "run106-support" / "package-run153-r4.py"
SPEC = importlib.util.spec_from_file_location("package_run153_r4", PACKAGE_PATH)
if SPEC is None or SPEC.loader is None:
    raise SystemExit("cannot import package-run153-r4.py")
PACKAGE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PACKAGE)

PHYSICAL = ROOT / "wifi-ax101/tests/run128-physical-ax101-validation.sh"
PHYSICAL_D = ROOT / "wifi-ax101/tests/run128-physical-ax101-scan.d"
EXPECTED = {
    PHYSICAL: "207014beb6b3babecccc2c1546780465e9b28546",
    PHYSICAL_D: "e51c4ed5417edfc8ec95ccbbd1b318caf7ae83f0",
}


class PackageIdentityTests(unittest.TestCase):
    def assert_git_blob_identity(self, path, expected):
        self.assertTrue(path.is_file(), str(path))
        self.assertEqual(PACKAGE.git_blob_sha(path), expected)
        git_hash = subprocess.run(
            ["git", "hash-object", str(path.relative_to(ROOT))],
            cwd=str(ROOT), check=True, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True
        ).stdout.strip()
        self.assertEqual(git_hash, expected)

    def test_physical_scan_shell_uses_git_blob_identity(self):
        self.assert_git_blob_identity(PHYSICAL, EXPECTED[PHYSICAL])

    def test_physical_scan_dtrace_uses_git_blob_identity(self):
        self.assert_git_blob_identity(PHYSICAL_D, EXPECTED[PHYSICAL_D])

    def test_sha256_is_not_accepted_as_git_blob_identity(self):
        for path, expected in EXPECTED.items():
            digest = PACKAGE.sha_file(path)
            self.assertEqual(len(digest), 64)
            self.assertEqual(len(expected), 40)
            self.assertNotEqual(digest, expected)

    def test_mutated_physical_script_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix="ax101-git-blob-mutant-") as td:
            mutant = Path(td) / "run128-physical-ax101-validation.sh"
            mutant.write_bytes(PHYSICAL.read_bytes() + b"\n# identity mutant\n")
            self.assertNotEqual(PACKAGE.git_blob_sha(mutant), EXPECTED[PHYSICAL])


def main():
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(PackageIdentityTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful():
        return 1
    print("R4_PACKAGE_GIT_BLOB_IDENTITY=PASS 2/2")
    print("R4_PACKAGE_IDENTITY_NEGATIVE_CONTROLS=PASS 2/2")
    return 0


if __name__ == "__main__":
    sys.exit(main())
