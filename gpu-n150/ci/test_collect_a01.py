#!/usr/bin/env python3
"""Exercise fail-closed partial collection and missing .o/.d pairing."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

COLLECT = Path(__file__).with_name("collect_a01.py")


class PartialCollectionTests(unittest.TestCase):
    def test_collection_survives_failure_before_sdk_proto_and_fails_closed(self):
        with tempfile.TemporaryDirectory(prefix="gpu-a01-partial-collect-") as temp:
            root = Path(temp)
            work = root / "work"
            workspace = root / "workspace"
            pair = work / "input/pair"
            for label in ("A0", "A1"):
                intel = pair / label / "usr/src/uts/intel"
                (intel / "drm_core/obj64/obj").mkdir(parents=True)
                (pair / f"{label}.sha256").write_text("", encoding="utf-8")
                # Deliberately omit the matching .d: collector must retain and report it.
                (intel / "drm_core/obj64/obj/orphan.o").write_bytes(b"object")
            (pair / "INPUTS.json").write_text(json.dumps({"stage":"INPUTS_ONLY"}), encoding="utf-8")
            (work / "input").mkdir(exist_ok=True)
            (work / "input/original.sha256").write_text("", encoding="utf-8")
            (workspace / "gpu-n150/ci").mkdir(parents=True)
            (workspace / "gpu-n150/ci/stage_pair.py").write_text("# fixture\n", encoding="utf-8")
            plan = workspace / "gpu-n150/evidence/run012/adln-plan"
            plan.mkdir(parents=True)
            (plan / "A1-inventory.diff").write_text("fixture\n", encoding="utf-8")
            (plan / "candidate.tus").write_text("fixture\n", encoding="utf-8")
            (workspace / "evidence").mkdir()

            result = subprocess.run([sys.executable, str(COLLECT), str(work), str(workspace)],
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            self.assertNotEqual(result.returncode, 0, result.stdout)
            collection_path = workspace / "outputs/collection.json"
            self.assertTrue(collection_path.is_file(), result.stderr)
            collected = json.loads(collection_path.read_text())
            self.assertEqual(set(collected["sets"]), {"A0", "A1"})
            errors = " ".join(collected["collection_errors"])
            self.assertIn("invalid source proof", errors)
            self.assertIn("0012-i915-lkpi-pci-lifecycle.patch", errors)
            self.assertTrue((workspace / "outputs/source-proof/INPUTS.json").is_file())
            for label in ("A0", "A1"):
                pairs = collected["sets"][label]["object_depfile_pairs"]
                self.assertEqual(pairs["result"], "FAIL")
                self.assertTrue(any(x.endswith("orphan.d") for x in pairs["missing_depfiles"]))
                self.assertIn("object/dependency pair inventory failed", " ".join(collected["collection_errors"]))
            for name in ("sdk-files.sha256", "sdk-provider-sha256.txt"):
                marker = (workspace / "outputs/shared/sdk" / name).read_text()
                self.assertIn("MISSING", marker)
            providers = (workspace / "outputs/shared/sdk/providers.tsv").read_text()
            self.assertIn("gfx_private\tMISSING", providers)


if __name__ == "__main__":
    unittest.main(verbosity=2)
