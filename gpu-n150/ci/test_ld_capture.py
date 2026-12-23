#!/usr/bin/env python3
"""Host-only tests for linker map capture; uses a fake linker, never a VM."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess as sp
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
WRAPPER = HERE / "ld_capture.py"


class LinkerCaptureTests(unittest.TestCase):
    def test_adds_memory_map_flag_and_records_exact_call(self):
        with tempfile.TemporaryDirectory(prefix="gpu-a01-linkmap-") as temp:
            root = Path(temp)
            fake = root / "ld-fake"
            args_file = root / "args.json"
            fake.write_text(
                "#!/usr/bin/env python3\n"
                "import json, os, sys\n"
                "open(os.environ['FAKE_LD_ARGS'],'w').write(json.dumps(sys.argv[1:]))\n"
                "print('FAKE LINK MAP drm_module.a(member.o)')\n",
                encoding="utf-8",
            )
            fake.chmod(0o755)
            maps = root / "maps"
            log = root / "invocations.jsonl"
            output = root / "build/obj64/drm_core"
            env = dict(os.environ, RUN012_REAL_LD=str(fake),
                       RUN012_LINK_MAP_DIR=str(maps), RUN012_LINK_INVOCATIONS=str(log),
                       FAKE_LD_ARGS=str(args_file))
            proc = sp.run([str(WRAPPER), "-ztype=kmod", "-o", str(output), "input.o"],
                          env=env, text=True, stdout=sp.PIPE, stderr=sp.PIPE)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            forwarded = json.loads(args_file.read_text())
            self.assertEqual(forwarded[0], "-m")
            self.assertIn("-o", forwarded)
            row, = [json.loads(x) for x in log.read_text().splitlines()]
            self.assertEqual(row["returncode"], 0)
            self.assertEqual(row["cwd"], str(Path.cwd()))
            self.assertTrue(Path(row["map"]).is_file())
            self.assertIn("FAKE LINK MAP", Path(row["map"]).read_text())

    def test_missing_output_still_gets_an_auxiliary_receipt(self):
        with tempfile.TemporaryDirectory(prefix="gpu-a01-linkmap-aux-") as temp:
            root = Path(temp)
            fake = root / "ld-fake"
            fake.write_text("#!/bin/sh\necho auxiliary-map\n", encoding="utf-8")
            fake.chmod(0o755)
            env = dict(os.environ, RUN012_REAL_LD=str(fake),
                       RUN012_LINK_MAP_DIR=str(root / "maps"),
                       RUN012_LINK_INVOCATIONS=str(root / "invocations.jsonl"))
            proc = sp.run([str(WRAPPER), "-V"], env=env, text=True,
                          stdout=sp.PIPE, stderr=sp.PIPE)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            row, = [json.loads(x) for x in (root / "invocations.jsonl").read_text().splitlines()]
            self.assertTrue(Path(row["map"]).name.startswith("ld-aux-"))

    def test_failed_link_is_logged_even_without_map_output(self):
        with tempfile.TemporaryDirectory(prefix="gpu-a01-linkmap-fail-") as temp:
            root = Path(temp)
            fake = root / "ld-fail"
            fake.write_text("#!/bin/sh\nexit 2\n", encoding="utf-8")
            fake.chmod(0o755)
            log = root / "invocations.jsonl"
            env = dict(os.environ, RUN012_REAL_LD=str(fake),
                       RUN012_LINK_MAP_DIR=str(root / "maps"),
                       RUN012_LINK_INVOCATIONS=str(log))
            proc = sp.run([str(WRAPPER), "-o", str(root / "build/module"), "bad.o"],
                          env=env, text=True, stdout=sp.PIPE, stderr=sp.PIPE)
            self.assertEqual(proc.returncode, 2)
            row, = [json.loads(x) for x in log.read_text().splitlines()]
            self.assertEqual(row["returncode"], 2)
            self.assertEqual(row["map_size"], 0)
            self.assertEqual(row["map_sha256"], __import__("hashlib").sha256(b"").hexdigest())


if __name__ == "__main__":
    unittest.main(verbosity=2)
